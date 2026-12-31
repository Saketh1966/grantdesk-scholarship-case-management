from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from source.grantdesk.api import app
from source.grantdesk.config import load_config
from source.grantdesk.db import enforce_zero_real_ids, init_and_seed_db


def test_rbac_completeness_discrepancy_and_duplicate_guard() -> None:
    cfg = load_config()
    with pytest.raises(ValueError, match="Privacy violation"):
        enforce_zero_real_ids(["applicant_alias", "aadhaar"], cfg.forbidden_real_id_keys)

    init_and_seed_db(cfg.db_path, n_seeded=100, reset=True)
    client = TestClient(app)

    r_h = client.get("/api/health")
    assert r_h.status_code == 200
    assert r_h.json()["human_interviews_conducted"] == 0
    assert r_h.json()["zero_real_ids_or_marksheets"] is True

    # 1. Applicant barred from reviewer discrepancy & decision controls (403)
    r_403_a = client.post(
        "/api/cases/GD-0002/flag-discrepancy",
        json={"note": "Missing income stamp"},
        headers={"X-Role": "applicant"},
    )
    assert r_403_a.status_code == 403
    r_403_b = client.post("/api/simulate-queue?hourly_capacity=4", headers={"X-Role": "applicant"})
    assert r_403_b.status_code == 403

    # 2. Submit incomplete case -> flagged needs_correction; duplicate -> 409
    app_payload = {
        "applicant_alias": "TestMockAlias_X9",
        "program_code": "STEM-FELLOW-2027",
        "need_tier": "High-Need",
        "deadline_hours": 5.0,
        "income_cert_meta": "MISSING_INCOME",
    }
    r1 = client.post("/api/cases", json=app_payload)
    assert r1.status_code == 200 and r1.json()["status"] == "needs_correction"
    cid = r1.json()["case_id"]

    r_dup = client.post("/api/cases", json=app_payload)
    assert r_dup.status_code == 409

    # 3. Applicant resubmits corrected stub -> reviewer approves -> priority queue wins
    r_res = client.post(f"/api/cases/{cid}/resubmit", json={"income_cert_meta": "mock_inc_v2.json"})
    assert r_res.status_code == 200 and r_res.json()["status"] == "ready_for_review"

    r_dec = client.post(
        f"/api/cases/{cid}/decision",
        json={"decision": "approved"},
        headers={"X-Role": "reviewer"},
    )
    assert r_dec.status_code == 200 and r_dec.json()["status"] == "approved"

    r_sim = client.post("/api/simulate-queue?hourly_capacity=4", headers={"X-Role": "reviewer"})
    assert r_sim.status_code == 200
    sim = r_sim.json()
    p_wait = sim["priority"]["urgent_complete_mean_wait_hours"]
    f_wait = sim["fifo"]["urgent_complete_mean_wait_hours"]
    assert p_wait < f_wait
