from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import plotly
from fastapi import FastAPI, Header, HTTPException, Query, Response
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .config import REPO_ROOT, load_config
from .db import (
    CYCLE_TERM,
    evaluate_completeness,
    get_conn,
    init_and_seed_db,
    simulate_reviewer_queues,
)

app = FastAPI(title="GrantDesk Scholarship Case Management", version="0.1.0")
app.mount("/static", StaticFiles(directory=str(REPO_ROOT / "frontend" / "static")), name="static")


class ApplicationSubmit(BaseModel):
    applicant_alias: str = Field(min_length=3, max_length=60)
    program_code: str = Field(default="STEM-FELLOW-2027")
    need_tier: str = Field(default="High-Need")
    deadline_hours: float = Field(default=8.0, gt=0.0, le=720.0)
    transcript_meta: str = Field(default="mock_transcript_stub.json")
    income_cert_meta: str = Field(default="mock_income_stub.json")
    id_stub_meta: str = Field(default="mock_alias_card.svg")
    essay_submitted: bool = Field(default=True)


class CorrectionUpload(BaseModel):
    transcript_meta: str = Field(default="mock_transcript_stub.json")
    income_cert_meta: str = Field(default="mock_income_stub.json")
    id_stub_meta: str = Field(default="mock_alias_card.svg")
    essay_submitted: bool = Field(default=True)


class DiscrepancyRequest(BaseModel):
    note: str = Field(min_length=4, max_length=200)


class DecisionRequest(BaseModel):
    decision: str = Field(pattern="^(approved|waitlisted|declined)$")


def _require_reviewer(role: str) -> None:
    if role.strip().lower() != "reviewer":
        raise HTTPException(
            status_code=403,
            detail="Forbidden: reviewer role required for discrepancy/decision actions",
        )


def _ensure_ready() -> Path:
    cfg = load_config()
    if not cfg.db_path.exists():
        init_and_seed_db(cfg.db_path, n_seeded=cfg.seeded_count, reset=False)
    return cfg.db_path


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    return HTMLResponse((REPO_ROOT / "frontend" / "index.html").read_text(encoding="utf-8"))


@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> Response:
    return Response(status_code=204)


@app.get("/assets/plotly.min.js", include_in_schema=False)
def plotly_asset() -> FileResponse:
    plotly_js = Path(plotly.__file__).resolve().parent / "package_data" / "plotly.min.js"
    return FileResponse(plotly_js, media_type="application/javascript")


@app.get("/api/health")
def health() -> dict[str, Any]:
    db_path = _ensure_ready()
    conn = get_conn(db_path)
    try:
        cnt = int(conn.execute("SELECT COUNT(*) FROM applications").fetchone()[0])
    finally:
        conn.close()
    return {
        "status": "ok",
        "dataset_mode": "SEEDED_FAKE_APPLICATIONS",
        "zero_real_ids_or_marksheets": True,
        "human_interviews_conducted": 0,
        "cases_count": cnt,
    }


@app.get("/api/summary")
def summary() -> dict[str, Any]:
    db_path = _ensure_ready()
    conn = get_conn(db_path)
    try:
        rows = [dict(r) for r in conn.execute("SELECT * FROM applications").fetchall()]
    finally:
        conn.close()

    sim = simulate_reviewer_queues(rows[:100], hourly_capacity=4, sla_hours=12.0)
    sla_alerts = [
        r
        for r in rows
        if r["status"] in {"ready_for_review", "needs_correction"} and r["age_hours"] > 12.0
    ]
    sla_alerts.sort(key=lambda r: -r["age_hours"])
    status_counts: dict[str, int] = {}
    for r in rows:
        status_counts[r["status"]] = status_counts.get(r["status"], 0) + 1

    return {
        "dataset_mode": "SEEDED_FAKE_APPLICATIONS",
        "human_interviews_conducted": 0,
        "total_cases": len(rows),
        "status_counts": status_counts,
        "sla_alerts_active": len(sla_alerts),
        "sla_alerts_top": sla_alerts[:8],
        "queue_simulation_100": sim,
    }


@app.get("/api/cases")
def list_cases(status: str = Query(default="all")) -> dict[str, Any]:
    db_path = _ensure_ready()
    conn = get_conn(db_path)
    try:
        rows = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM applications ORDER BY completeness_score DESC, deadline_hours ASC"
            ).fetchall()
        ]
    finally:
        conn.close()
    filtered = [r for r in rows if status == "all" or r["status"] == status]
    return {"count": len(filtered), "cases": filtered[:30]}


@app.post("/api/cases")
def submit_application(req: ApplicationSubmit) -> dict[str, Any]:
    db_path = _ensure_ready()
    conn = get_conn(db_path)
    try:
        dup = conn.execute(
            "SELECT case_id FROM applications WHERE UPPER(applicant_alias)=UPPER(?) "
            "AND UPPER(program_code)=UPPER(?) AND cycle_term=?",
            (req.applicant_alias.strip(), req.program_code.strip(), CYCLE_TERM),
        ).fetchone()
        if dup is not None:
            raise HTTPException(
                status_code=409,
                detail=f"Duplicate active application detected: {dup['case_id']}",
            )
        comp, miss = evaluate_completeness(
            req.transcript_meta, req.income_cert_meta, req.id_stub_meta, req.essay_submitted
        )
        status = "needs_correction" if comp < 1.0 else "ready_for_review"
        cur_cnt = int(conn.execute("SELECT COUNT(*) FROM applications").fetchone()[0]) + 1
        cid = f"GD-{cur_cnt:04d}"
        now_iso = datetime.now(timezone.utc).isoformat()
        conn.execute(
            """
            INSERT INTO applications (
                case_id, applicant_alias, program_code, cycle_term, need_tier,
                deadline_hours, age_hours, transcript_meta, income_cert_meta,
                id_stub_meta, essay_submitted, completeness_score, missing_fields,
                status, discrepancy_note, created_at_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                cid,
                req.applicant_alias.strip(),
                req.program_code.strip(),
                CYCLE_TERM,
                req.need_tier,
                req.deadline_hours,
                0.1,
                req.transcript_meta,
                req.income_cert_meta,
                req.id_stub_meta,
                1 if req.essay_submitted else 0,
                comp,
                ",".join(miss),
                status,
                f"Missing: {', '.join(miss)}" if miss else None,
                now_iso,
            ),
        )
        conn.commit()
    finally:
        conn.close()
    return {"case_id": cid, "completeness_score": comp, "missing": miss, "status": status}


@app.post("/api/cases/{case_id}/flag-discrepancy")
def flag_discrepancy(
    case_id: str,
    req: DiscrepancyRequest,
    x_role: str = Header(default="applicant"),
) -> dict[str, Any]:
    _require_reviewer(x_role)
    db_path = _ensure_ready()
    conn = get_conn(db_path)
    try:
        res = conn.execute(
            "UPDATE applications SET status='needs_correction', discrepancy_note=? WHERE case_id=?",
            (req.note.strip(), case_id),
        )
        conn.commit()
        if res.rowcount == 0:
            raise HTTPException(status_code=404, detail="Case not found")
    finally:
        conn.close()
    return {"case_id": case_id, "status": "needs_correction", "note": req.note.strip()}


@app.post("/api/cases/{case_id}/resubmit")
def resubmit_correction(case_id: str, req: CorrectionUpload) -> dict[str, Any]:
    db_path = _ensure_ready()
    conn = get_conn(db_path)
    try:
        comp, miss = evaluate_completeness(
            req.transcript_meta, req.income_cert_meta, req.id_stub_meta, req.essay_submitted
        )
        new_status = "ready_for_review" if comp >= 1.0 else "needs_correction"
        res = conn.execute(
            """
            UPDATE applications
            SET transcript_meta=?, income_cert_meta=?, id_stub_meta=?, essay_submitted=?,
                completeness_score=?, missing_fields=?, status=?, discrepancy_note=NULL
            WHERE case_id=?
            """,
            (
                req.transcript_meta,
                req.income_cert_meta,
                req.id_stub_meta,
                1 if req.essay_submitted else 0,
                comp,
                ",".join(miss),
                new_status,
                case_id,
            ),
        )
        conn.commit()
        if res.rowcount == 0:
            raise HTTPException(status_code=404, detail="Case not found")
    finally:
        conn.close()
    return {"case_id": case_id, "completeness_score": comp, "status": new_status}


@app.post("/api/cases/{case_id}/decision")
def record_decision(
    case_id: str,
    req: DecisionRequest,
    x_role: str = Header(default="applicant"),
) -> dict[str, Any]:
    _require_reviewer(x_role)
    db_path = _ensure_ready()
    conn = get_conn(db_path)
    try:
        res = conn.execute(
            "UPDATE applications SET status=? WHERE case_id=?", (req.decision, case_id)
        )
        conn.commit()
        if res.rowcount == 0:
            raise HTTPException(status_code=404, detail="Case not found")
    finally:
        conn.close()
    return {"case_id": case_id, "status": req.decision}


@app.post("/api/simulate-queue")
def run_queue_sim(
    hourly_capacity: int = Query(default=4, ge=1, le=20),
    x_role: str = Header(default="applicant"),
) -> dict[str, Any]:
    _require_reviewer(x_role)
    db_path = _ensure_ready()
    conn = get_conn(db_path)
    try:
        rows = [dict(r) for r in conn.execute("SELECT * FROM applications LIMIT 100").fetchall()]
    finally:
        conn.close()
    return json.loads(json.dumps(simulate_reviewer_queues(rows, hourly_capacity=hourly_capacity)))
