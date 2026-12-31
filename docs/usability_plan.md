# Proposed Usability Plan — GrantDesk

> **Execution Disclosure**: **`0` live human interviews conducted.** The 5 tasks below specify an unexecuted moderated usability protocol prior to institutional deployment.

## 5 Proposed Usability Tasks (Unexecuted — 0 Interviews)
1. **Unique Application Filing**: Submit a synthetic scholarship application (`STEM-2027`) with transcript/income stub metadata and confirm immediate completeness score feedback (`100%`).
2. **Duplicate Prevention Clarity**: Resubmit the same `(applicant_alias, program_code, cycle_term)` and evaluate whether the `HTTP 409` duplicate dialog clearly directs back to the active case ID.
3. **RBAC Role Awareness**: Attempt reviewer action while toggled to `applicant` role and verify messaging clearly distinguishes applicant vs reviewer controls (`403` guard).
4. **Discrepancy & Resubmission Loop**: Switch to `reviewer`, flag missing income metadata on a case, switch back to `applicant`, and attach the corrected stub to return the case to `ready_for_review`.
5. **SLA Breach & Priority Queue Replay**: Inspect red `>12h` overdue alerts and trigger the 100-case FIFO vs Priority reviewer queue replay chart.
