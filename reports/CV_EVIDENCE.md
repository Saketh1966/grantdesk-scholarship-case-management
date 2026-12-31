# CV Evidence — GrantDesk (`grantdesk-scholarship-case-management`)

- **Repository**: `https://github.com/Saketh1966/grantdesk-scholarship-case-management`
- **Implementation Commit SHA**: `9a4d1e391719efdc7a7486a4052a7fd5c2687d56`
- **Status**: `VERIFIED_SEEDED_PRODUCT`
- **Data Mode & Privacy**: `SEEDED_FAKE_APPLICATIONS` (`100` fake applicant aliases & mock doc stubs; zero real government IDs or real marksheets; **`0` live human interviews conducted**)
- **Verification**:
  - `ruff check .`: 0 errors
  - `pytest -v`: 1/1 passed in 5.66s (`test_rbac_completeness_discrepancy_and_duplicate_guard`)
  - `scripts/smoke_e2e.py`: `case_rows=10, plotly_svgs=3, console_errors=0, page_errors=0`

## CV Bullets (<= 115 chars each)
1. `Built SQLite+FastAPI scholarship dossier system on 100 fake profiles with zero real IDs; 0 human interviews.`
2. `Cut simulated urgent-complete reviewer wait from 4.28h (FIFO, 27.8% SLA breach) to 0.50h (0.0% breach).`
3. `Verified dossier completeness scoring, discrepancy resubmission loop, 409 dedupe, 403 RBAC, Playwright UI.`
