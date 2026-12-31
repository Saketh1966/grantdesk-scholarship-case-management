# GrantDesk — Scholarship Case Management & Reviewer Queue PRD

> **Data & Research Disclosure (`SEEDED_FAKE_APPLICATIONS`)**: Uses `100` synthetic applicant aliases and mock document stub metadata only. **Zero real government IDs, SSNs/Aadhaar/passports, or real marksheets are stored, and `0` live human user interviews were conducted.**

## 1. Overview & Objectives
Scholarship committees face last-minute submission surges where near-deadline, complete, high-need applications get stuck behind earlier incomplete drafts lacking income verification or transcript hashes, leading to missed award cycles and ad-hoc email chains over missing pages.

## 2. Core Capabilities & Guardrails
1. **Fake Alias Profiles & Privacy Barrier (`enforce_zero_real_ids`)**: Explicitly blocks real ID fields (`ssn`, `aadhaar`, `passport_number`, `bank_account_number`); applicants use mock aliases and SVG/hash attachment stubs (`transcript_stub_ok`, `income_stub_ok`).
2. **Automated Completeness Check**: Scores each submission across 4 required items (`transcript_meta`, `income_cert_meta`, `id_stub_meta`, `essay_submitted`), marking missing fields explicitly (`completeness_score < 1.0`) and routing discrepancies back via `needs_correction`.
3. **FIFO vs Priority Reviewer Queue Simulation (`100` seeded cases)**: Compares FIFO review order against Completeness+Deadline Priority (`verified complete dossiers with earliest disbursement deadline first`) under fixed reviewer capacity (`4 cases/hr`).
4. **Discrepancy / Resubmission Loop & Duplicate Prevention**: Prevents duplicate `(applicant_alias, program_code, cycle_term)` filings (`HTTP 409 Conflict`); allows applicants to submit corrected document stubs, automatically upgrading status from `needs_correction` back to `ready_for_review`.
5. **Strict RBAC Separation**: `X-Role: applicant` receives `HTTP 403 Forbidden` on reviewer-only endpoints (`/flag-discrepancy`, `/decision`, `/simulate-queue`).
