# Event Schema & Product Metrics — GrantDesk

> **Disclosure**: `0` live human interviews conducted.

## Event Schema
| Event Name | Trigger | Properties |
|---|---|---|
| `application_submitted` | New unique dossier persisted | `case_id`, `program_code`, `completeness_score` |
| `duplicate_submission_blocked` | `(alias, program, cycle)` active match rejected | `existing_case_id` |
| `discrepancy_flagged` | Reviewer marks missing/unreadable doc stub | `case_id`, `reason`, `role=reviewer` |
| `correction_resubmitted` | Applicant attaches updated doc stub | `case_id`, `new_completeness_score` |
| `review_decision_recorded` | Reviewer approves/waitlists/denies case | `case_id`, `decision`, `wait_hours` |

## Success Metrics (North Star & Guardrails)
- **Complete Urgent Case Wait Time (Priority vs FIFO)**: `simulated urgent_mean_wait_hours` & SLA breach rate (`>12h`).
- **Discrepancy Turnaround Closure Rate**: `% of needs_correction cases resubmitted cleanly`.
- **Zero PII/Real-ID Incidents**: `0` blocked sensitive ID fields ingested.
