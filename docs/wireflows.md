# Wireflows & Roles — GrantDesk

> **Disclosure**: `0` live human interviews conducted; synthetic mock applicant dossiers only.

## Wireflow 1: Applicant Dossier Submission & Correction Loop
`Applicant Alias Onboarding` -> `Program + Mock Doc Stub Intake` -> `Duplicate Guard Check (409 on double filing)` -> `Automated Completeness Validator` -> `[If Complete -> Reviewer Priority Queue]` / `[If Reviewer Flags Discrepancy -> Applicant Resubmits Stub -> Re-enters Ready Queue]`

## Wireflow 2: Reviewer Queue & SLA Dispatch
`Reviewer Role Selected` -> `SLA Alerts (>12h) + Priority Queue Sorted by (Completeness=100%, Earliest Deadline)` -> `Flag Discrepancy` OR `Approve / Waitlist Decision` -> `FIFO vs Priority Replay Chart`
