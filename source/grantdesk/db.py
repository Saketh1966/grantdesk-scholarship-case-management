from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

PROGRAMS = ["STEM-FELLOW-2027", "FIRST-GEN-SCHOLAR", "CIVIC-GRANT-2027", "RESEARCH-MERIT"]
CYCLE_TERM = "2027-SPRING"


def enforce_zero_real_ids(keys: list[str] | tuple[str, ...], forbidden: tuple[str, ...]) -> None:
    overlap = {k.lower() for k in keys} & {f.lower() for f in forbidden}
    if overlap:
        raise ValueError(
            f"Privacy violation: real government ID/marksheet keys blocked: {sorted(overlap)}"
        )


def evaluate_completeness(
    transcript_meta: str | None,
    income_cert_meta: str | None,
    id_stub_meta: str | None,
    essay_submitted: bool,
) -> tuple[float, list[str]]:
    missing: list[str] = []
    if not transcript_meta or "MISSING" in transcript_meta.upper():
        missing.append("transcript_meta")
    if not income_cert_meta or "MISSING" in income_cert_meta.upper():
        missing.append("income_cert_meta")
    if not id_stub_meta or "MISSING" in id_stub_meta.upper():
        missing.append("id_stub_meta")
    if not essay_submitted:
        missing.append("essay_submitted")
    score = round((4 - len(missing)) / 4.0, 2)
    return score, missing


def get_conn(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_and_seed_db(db_path: Path, n_seeded: int = 100, reset: bool = False) -> None:
    if reset and db_path.exists():
        db_path.unlink()
    conn = get_conn(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS applications (
                case_id TEXT PRIMARY KEY,
                applicant_alias TEXT NOT NULL,
                program_code TEXT NOT NULL,
                cycle_term TEXT NOT NULL,
                need_tier TEXT NOT NULL,
                deadline_hours REAL NOT NULL,
                age_hours REAL NOT NULL,
                transcript_meta TEXT NOT NULL,
                income_cert_meta TEXT NOT NULL,
                id_stub_meta TEXT NOT NULL,
                essay_submitted INTEGER NOT NULL,
                completeness_score REAL NOT NULL,
                missing_fields TEXT NOT NULL,
                status TEXT NOT NULL,
                discrepancy_note TEXT,
                created_at_utc TEXT NOT NULL,
                UNIQUE(applicant_alias, program_code, cycle_term)
            );
            """
        )
        cnt = int(conn.execute("SELECT COUNT(*) FROM applications").fetchone()[0])
        if cnt == 0:
            rows = []
            now_iso = datetime(2026, 12, 10, 9, 0, tzinfo=timezone.utc).isoformat()
            for idx in range(1, n_seeded + 1):
                alias = f"ApplicantAlias_{idx:03d}"
                prog = PROGRAMS[idx % len(PROGRAMS)]
                need = "High-Need" if idx % 3 != 0 else "Standard"
                deadline_h = round(float(4.0 if idx % 4 == 0 else (18.0 + (idx % 48))), 1)
                age_h = round(float(2.0 + ((idx * 3.7) % 30.0)), 1)
                t_ok = "mock_transcript_stub.json"
                i_ok = "MISSING_INCOME" if idx % 5 == 0 else "mock_income_stub.json"
                d_ok = "mock_alias_card.svg"
                ess = 0 if idx % 9 == 0 else 1
                comp, miss = evaluate_completeness(t_ok, i_ok, d_ok, bool(ess))
                status = (
                    "needs_correction"
                    if comp < 1.0
                    else ("approved" if idx % 6 == 1 else "ready_for_review")
                )
                note = f"Resubmit {', '.join(miss)}" if miss else None
                rows.append(
                    (
                        f"GD-{idx:04d}",
                        alias,
                        prog,
                        CYCLE_TERM,
                        need,
                        deadline_h,
                        age_h,
                        t_ok,
                        i_ok,
                        d_ok,
                        ess,
                        comp,
                        ",".join(miss),
                        status,
                        note,
                        now_iso,
                    )
                )
            conn.executemany(
                """
                INSERT INTO applications (
                    case_id, applicant_alias, program_code, cycle_term, need_tier,
                    deadline_hours, age_hours, transcript_meta, income_cert_meta,
                    id_stub_meta, essay_submitted, completeness_score, missing_fields,
                    status, discrepancy_note, created_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
            conn.commit()
    finally:
        conn.close()


def simulate_reviewer_queues(
    cases: list[dict[str, Any]],
    hourly_capacity: int = 4,
    sla_hours: float = 12.0,
) -> dict[str, Any]:
    """Replay 100 seeded cases under FIFO vs Completeness+Deadline Priority."""
    items = sorted(cases, key=lambda r: r["case_id"])

    def _run(mode: str) -> dict[str, Any]:
        arrivals = [dict(c, arrival_hour=float(i // 6)) for i, c in enumerate(items)]
        backlog: list[dict[str, Any]] = []
        idx = 0
        hour = 0.0
        waits_all: list[float] = []
        waits_urgent: list[float] = []
        urgent_breaches = 0

        while idx < len(arrivals) or backlog:
            while idx < len(arrivals) and arrivals[idx]["arrival_hour"] <= hour:
                backlog.append(arrivals[idx])
                idx += 1
            if mode == "priority":
                # Ready complete dossiers with nearest deadlines & high need first
                backlog.sort(
                    key=lambda c: (
                        0 if c["completeness_score"] >= 1.0 else 1,
                        c["deadline_hours"],
                        0 if c["need_tier"] == "High-Need" else 1,
                        c["arrival_hour"],
                    )
                )
            else:
                backlog.sort(key=lambda c: (c["arrival_hour"], c["case_id"]))

            served = backlog[:hourly_capacity]
            backlog = backlog[hourly_capacity:]
            for c in served:
                wait_h = max(0.5, (hour - c["arrival_hour"]) + 0.5)
                waits_all.append(wait_h)
                if c["deadline_hours"] <= 12.0 and c["completeness_score"] >= 1.0:
                    waits_urgent.append(wait_h)
                    if wait_h > sla_hours * 0.5:
                        urgent_breaches += 1
            hour += 1.0

        return {
            "policy": mode,
            "cases_replayed": len(items),
            "overall_mean_wait_hours": round(float(np.mean(waits_all)), 2),
            "urgent_complete_mean_wait_hours": (
                round(float(np.mean(waits_urgent)), 2) if waits_urgent else 0.0
            ),
            "urgent_sla_breach_rate": (
                round(urgent_breaches / max(1, len(waits_urgent)), 4)
            ),
        }

    return {
        "mode": "SEEDED_FAKE_APPLICATIONS_SIMULATION",
        "hourly_reviewer_capacity": hourly_capacity,
        "fifo": _run("fifo"),
        "priority": _run("priority"),
    }
