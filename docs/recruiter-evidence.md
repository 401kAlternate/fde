# Relay recruiter evidence walkthrough

**Engineering exercises: 4/4 passed (PASS).**

Independent synthetic engineering exercises; not paid client deployments, measured ROI, or hosted acceptance.

The engineering check and AI quality gate are separate: a justified HOLD is a valid outcome.

Case implementation source ref (caller supplied): `1c119f77b7dbe9e5435a82969db132a4066f6c74`. Local snapshot rerun on December 22, 2026 using the new recruiter runner and case code/fixtures checked byte-for-byte against that ref.

## 001 — Support operations: PASS

**Customer problem:** Turn intake into an auditable, human-approved workflow.

- 9/9 acceptance checks passed
- PASS: Customer intake — Three synthetic cases
- PASS: Retry-safe integration — Repeated event returns original case; no duplicate
- PASS: Background AI shadow — Three durable jobs, three persisted advisory predictions
- PASS: SLA escalation — Simulated clock: 25 hours after intake, target 24 hours
- PASS: Human review and resolution — Three scripted human decisions; three resolved cases
- PASS: Ambiguous delivery recovery — Mock receiver; retry blocked; verified synthetic receipt recorded
- PASS: Notification outbox — Three mock receiver acceptances; no external network calls
- PASS: CRM reconciliation — Three mocked CRM receipts
- PASS: Audit and persisted state — 9 lifecycle events; escalation history retained

**Evidence boundary:** Synthetic isolated local acceptance exercise; no live integrations or customer data

## 002 — Backlog migration: PASS

**Customer problem:** Recover lost import acknowledgments without duplicate cases.

- 1000 input rows; 900 unique records
- 18 discarded acknowledgments; 900 acknowledged on replay
- 900 persisted cases, 900 intake receipts, 900 shadow jobs
- SQLite integrity: ok

**Evidence boundary:** Synthetic local loopback HTTP; injected client receipt discard after successful response, not a real network outage or customer deployment.

## 003 — CRM outage recovery: PASS

**Customer problem:** Reconcile uncertain writes before safely retrying.

- 100 synthetic cases; 40 initially uncertain
- 40 blind retries blocked; 40 audited reconciliations
- 100 locally synced; 100 receiver records; 0 duplicates
- SQLite integrity: ok

**Evidence boundary:** synthetic localhost HTTP; non-idempotent SQLite receiver; deliberately closed connections

## 004 — AI release decision: PASS

**Customer problem:** Evaluate a candidate and retain human review.

- 105 frozen examples; 41 corrected errors; 6 new errors
- Synthetic quality gate: FAIL
- Deployment decision: HOLD_SHADOW_ONLY
- Human approval required: True
- Production promotion allowed: False

**Evidence boundary:** frozen synthetic fixtures; not independent customer ground truth

## Reproduce

```sh
python -m pip install -r requirements-api.txt
python recruiter_check.py
```

For machine-readable output: `python recruiter_check.py --format json`.
This is an execution snapshot of synthetic cases, not a customer sign-off.
