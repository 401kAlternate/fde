# Concurrent capacity benchmark — 19 December 2026

## Customer question

Can the single-node Relay pilot sustain concurrent, human-reviewed case intake,
assignment and resolution without losing acknowledged work or producing duplicate
outbox/audit records? This is a local technical capacity experiment, not a claim
of real customer demand, cloud performance or production readiness.

## Method

Run from the repository root:

```sh
python -m pip install -r requirements-api.txt -r requirements.txt
python concurrent_benchmark.py --cases 300 --clients 20 --require-pass
python concurrent_benchmark.py --cases 10000 --clients 20 --require-pass
```

The harness starts an isolated single-process Uvicorn server on a dynamically
allocated loopback TCP port, uses a generated temporary test token and a new
temporary database, and never targets Render or an existing customer database.
Twenty concurrent clients each perform a sequential intake, approval and
resolution for each assigned case. Each HTTP latency includes request handling
and response JSON decoding. The entire workload includes client startup; database
initialization and server startup are outside its timed section. The test uses
synthetic local shadow inference and no live provider, external CRM, notification
delivery, WAN or human handling. No automatic retry is used. After requests
finish and the server stops, a fresh connection verifies exact case IDs,
acknowledged IDs, resolution states, outbox payloads, per-case lifecycle event
order, assignments, review decisions, shadow predictions and SQLite integrity.
The explicit provisional gate is: every requested case resolved, every
expected request made, no failed requests or mismatches, no lost or
unacknowledged records, and aggregate request p95 below 500 ms. CI runs a
100-case/10-client smoke workload rather than relying on the saved report.

## Implementation

- Core lifecycle schema migrated transactionally using SQLite user_version=1.
  Version 0 (legacy databases) is adopted additively with CREATE IF NOT EXISTS;
  future versions are rejected rather than silently downgraded.
- New local files request WAL before the migration; concurrent initialization
  rechecks the schema version under BEGIN IMMEDIATE. Lock contention may retain
  the existing journal mode. The observed benchmark used WAL. Connections
  retain a 10-second busy timeout and FULL synchronous mode.
- Indexes cover status/creation, case event lookup and shadow timestamps.
  Return stage snapshots from the same write transaction instead of opening a
  second connection after committing. Read summary counts in one transaction.
- Tests cover legacy-data preservation, rejection of newer schemas, simultaneous
  cold initialization, and eight competing review/resolution attempts with
  exactly one successful transition at each stage.
- Existing integration-specific tables retain their own initialization code.
  This migration is additive, not a retroactive audit backfill.

## Results (local execution)

| Workload | Cases | Clients | HTTP requests | p95 HTTP | Cases/s | Integrity |
|---|---:|---:|---:|---:|---:|---|
| Previous code (rollback journal) | 300 | 20 | 900 | 107.2 ms | 88.7 | PASS |
| Optimized code (WAL) | 300 | 20 | 900 | 98.3 ms | 99.7 | PASS |
| Optimized code (WAL) | 10,000 | 20 | 30,000 | 90.8 ms | 111.3 | PASS |

Full run: 89.817 s wall time, 70.040 process CPU seconds (client and server),
p50 52.7 ms, p99 133.7 ms, lifecycle p95 243.5 ms. Stage p95: intake 91.5 ms,
approve 90.2 ms, resolve 90.6 ms. 10,000 case rows, 10,000 resolved cases,
10,000 outbox records, 30,000 ordered lifecycle events, 10,000 assignments,
10,000 review decisions, 10,000 shadow predictions. Zero failed HTTP requests,
lost acknowledgments, unacknowledged database rows, unavailable shadow results
or recorded consistency mismatches. SQLite integrity_check returned ok.

Environment: Python 3.12.16, SQLite 3.55.0, Linux x86_64, 9 logical CPUs
reported by the environment, shared sandbox with unspecified CPU quotas.
Process CPU includes client and server; no isolated server CPU or memory
profiling was performed. The short before/after result is one run per
configuration, not a repeated statistical experiment; workload throughput
improvement is observed rather than guaranteed.

Raw reports: [before-300](benchmarks/2026-12-19-before-300.json),
[after-300](benchmarks/2026-12-19-after-300.json),
[after-10000](benchmarks/2026-12-19-after-10000.json).
Deployment & demo displays the saved full-run snapshot.

## Gate decision and next milestone

**PASS local single-process capacity gate; NO-GO for production.** The proposed
500 ms threshold is not an industry benchmark. SQLite WAL still has one writer,
is intended for a local filesystem, and must not be treated as shared storage
between separately hosted services. Back up a live database using SQLite's
consistent backup mechanism, not a standalone copy of its main file while WAL
writes are active. Use a dedicated Relay database; do not change user_version
manually. PostgreSQL migration, multi-process validation, crash/power-loss
durability proofs, tenant isolation, staging receiver, live model and real
customer acceptance remain outstanding.
