# FDE project 002 — Service-desk backlog migration

**Delivery status:** GO for an isolated synthetic cutover; NO-GO for a production customer migration.
This is an implemented real-world migration workflow, not a claim of a real customer engagement.

[Delivery issue #13](https://github.com/401kAlternate/fde/issues/13) · [Migration implementation](../batch_intake.py) · [Rehearsal](../batch_migration_demo.py) · [Recorded evidence](benchmarks/2026-12-21-batch-migration.json)

## Problem, stakeholders and discovery

An existing service desk exports a backlog of open tickets. Re-keying requests manually creates delay; retrying an interrupted migration without external identifiers can duplicate work. A support operations lead needs exact reconciliation, a migration operator needs a reviewable cutover, and a security reviewer needs strict data and access boundaries.

Discovery questions for a real customer: which source owns the stable ID? Are open tickets the correct migration scope? Do IDs contain personal information? Is the export a consistent snapshot? Which fields must be preserved? Who approves the new queue and exceptions? These are questions to validate, not interview findings. This case intentionally supports only ticket ID and message, not historical timestamps, attachments, owners or source status.

## Delivered capability

- Local Customer intake → **Service-desk backlog import (synthetic CSV)**. Enter a stable source namespace and select a CSV; preflight validates before committing. Explicit synthetic-data confirmation gates apply. No file uploader in public sandbox.
- CLI dry run by default. A deliberate `--apply` uses the scoped intake API on a literal loopback HTTP URL. Token comes from the environment, not arguments or reports; redirects and proxies are not used.
- Exact header `ticket_id,message`; UTF-8 (optional BOM), up to 2 MiB and 1,000 data records. Messages are preserved exactly, nonblank and at most 10,000 characters; opaque IDs and namespaces have strict ASCII bounds. Exact duplicates in a file collapse into one submission. Conflicting duplicate IDs or invalid data fail the entire preflight before intake.
- Stable key `csv:<source>:<ticket_id>` integrates with the existing durable intake receipt transaction. Replays return the original case ID without creating duplicate cases, events or shadow jobs; review/resolution state remains intact. Namespace plus ID must never be reused for a different source record.
- Row outcomes contain record number, status, case ID when acknowledged and a bounded reason code. Acknowledged means confirmed original receipt, **not necessarily new creation**. Unknown means the caller cannot establish whether persistence occurred. A 409 conflict is not auto-retried as a changed payload. An auth failure stops later submissions. No all-or-nothing batch transaction after preflight: each unique row commits independently.

## Reproduce

From the repository root, with dependencies installed:

```sh
# Validation only — no token, API, or database needed
python batch_intake.py fixtures/service_desk_export.csv --source demo-service-desk

# With local Compose running, set your local intake token securely.
# FDE_INTAKE_TOKEN (preferred) or FDE_API_TOKEN, never production credentials.
python batch_intake.py fixtures/service_desk_export.csv --source demo-service-desk --apply
# Repeat the identical command to reconcile any unknown acknowledgments.

# Automated tests and isolated loopback rehearsal
python -m unittest discover -s tests -p test_batch_intake.py -v
python batch_migration_demo.py
```

The rehearsal starts its own temporary API and database, uses a generated token, makes real loopback HTTP requests, discards selected client receipts **after** actual responses, reviews/resolves one ticket and verifies storage. It does not contact a real customer, Render or an external provider.

## Actual acceptance results (21 December 2026)

| Check | Measured result |
|---|---:|
| Input records | 1,000 |
| Unique records / exact duplicates | 900 / 100 |
| First-pass acknowledged | 882 |
| Deliberately discarded acknowledgments | 18 |
| Unchanged replay acknowledged | 900 |
| Persistent cases / receipts / queued shadow jobs | 900 / 900 / 900 |
| Case events | 902 (900 intake + approval + resolution) |
| Outbox records / review decisions | 1 / 1 |
| Conflicting payload | Rejected |
| Resolved case after replay | Preserved |
| SQLite integrity | ok |
| First pass / replay | 1.661 s / 1.391 s, local run |
| Rehearsal assertions | 8/8 passed |
| Targeted regression tests | 7/7 passed locally |

See the JSON report for the recorded run. Timings are an observed local measurement, not a production throughput promise; jobs were queued, not executed. Injected receipt discard demonstrates recovery logic, not a real network outage simulation. No handling-time savings, production migration or ROI measured.

## Cutover runbook

1. Freeze/export a bounded synthetic snapshot; choose a stable, opaque source namespace. Keep the original file unchanged and restrict access to it.
2. Dry-run; if any validation error appears, correct the source with its owner before applying. Do not silently drop invalid rows.
3. Obtain operator authorization before apply. Review row report; persist it privately if needed. Do not include payloads or tokens in incident records.
4. For unknown or interrupted rows, replay the **same** export with the same namespace. Resolve conflicts with the source owner, never generate new keys simply to bypass a conflict. Check current lifecycle state separately through the operator workspace or operator API.
5. Reconcile acknowledged unique count and source IDs against the snapshot; verify sample audit/assignment/outbox and queue size. Imported tickets remain pending human approval.
6. If cutover is unacceptable, stop further imports, retain receipts and source snapshot, and use a customer-approved reconciliation/restore plan. No automated destructive rollback is provided.

## Decision and next field acceptance

The synthetic workflow is complete. Before actual customer migration: consented representative export; secure staging and data review; field mapping, checkpointing beyond the bounded pilot, tenant-scoped namespace, source snapshot/owner reconciliation, backup and tested recovery, independent security and sponsor acceptance. No real customer data should enter this public portfolio.
