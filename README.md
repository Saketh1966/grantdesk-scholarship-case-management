# GrantDesk — Scholarship Case Management & Reviewer Priority Queue

> **Mock Profiles Disclosure (`SEEDED_FAKE_APPLICATIONS`)**: Powered by `100` synthetic applicant aliases and mock document stubs stored in SQLite. **Zero real government IDs (SSNs/Aadhaar/passports) or real academic transcripts are ingested, and `0` live human interviews were conducted** (`docs/usability_plan.md`).

## Capabilities & Reviewer Queue Simulation
- **Privacy & Completeness Guard (`source/grantdesk/`)**: Explicit real-ID blocklist (`enforce_zero_real_ids`), deterministic `(applicant_alias, program_code, cycle_term)` duplicate rejection (`HTTP 409`), 4-field dossier completeness validator routing incomplete cases to `needs_correction`, discrepancy/resubmission loop, and RBAC reviewer separation (`HTTP 403` for applicant role).
- **100-Case Queue Simulation (`SEEDED_FAKE_APPLICATIONS_SIMULATION`, `4 cases/hr` cap)**:

| Queue Policy | Replayed | Overall Mean Wait | Urgent Complete Wait | Urgent >6h SLA Breach |
|---|---:|---:|---:|---:|
| `FIFO` | `100` | `4.66h` | `4.28h` | `27.78%` |
| `Priority` | `100` | `4.66h` | `0.50h` | `0.00%` |

- **Product Specs (`docs/`)**: [PRD.md](docs/PRD.md), [wireflows.md](docs/wireflows.md), [event_schema_and_metrics.md](docs/event_schema_and_metrics.md), [usability_plan.md](docs/usability_plan.md).

## Quickstart & Verification
```bash
python -m venv .venv && .\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python scripts\run_seed_and_report.py
.\.venv\Scripts\python -m ruff check . && .\.venv\Scripts\python -m pytest -v
.\.venv\Scripts\uvicorn source.grantdesk.api:app --port 8022
```
