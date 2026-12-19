# Durable shadow inference worker — implemented 19 December 2026

## Customer problem

Slow or failed experimental inference must not block intake or human routing.
The pilot can optionally defer its local shadow model to a same-host process.
This is deliberately not an automated webhook/CRM sender: ambiguous external
delivery still requires reconciliation and external idempotency.

## Architecture and transactional invariants

Set RELAY_SHADOW_ASYNC=1 on the intake service (default is synchronous).
The incumbent prediction, pending case, intake event and queued shadow job
commit in one SQLite transaction. The job refers to the case ID and pinned
model version, with no duplicate message or provider secret. Schema version 2
adds the queue and index; existing cases/predictions remain unchanged and
historical cases are not backfilled.

A worker uses BEGIN IMMEDIATE to claim one due job. The claim commits before
inference. Each claim increments attempts and sets a unique fencing token and
lease expiration (30 seconds by default). Other workers cannot claim an
unexpired lease. When a lease expires, another worker may claim it, even if
the earlier computation is still running. The old lease cannot complete or
fail the new attempt. Final expired attempts become dead on a subsequent poll.
The transaction that marks a job succeeded also inserts exactly one prediction.
A stale completion cannot publish; a crash before commit leaves a recoverable
lease. This provides at-least-once computation, not exactly-once execution.

Inference errors retry after 1 then 2 seconds. At three total attempts,
the job is dead; it does not reset itself or retry indefinitely. Only generic
error codes are stored. A model-version mismatch fails safely rather than
reporting results under the wrong model. The worker is local deterministic
inference, with no network calls. It never auto-approves a case. A prediction
may arrive after manual approval, remaining advisory.

## Run the optional worker

In two terminals on the same host with a dedicated persistent local file:

```sh
export FDE_DB=/path/to/relay.sqlite
export RELAY_SHADOW_ASYNC=1
# Configure existing API token/password securely as documented.
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```

In another terminal with the same database path:

```sh
python shadow_worker.py --db /path/to/relay.sqlite
```

--once performs one claim attempt; --drain processes currently claimable work
then exits (it does not wait for future backoff or leases). The continuous
worker polls every second by default and must be supervised/restarted by an
operator. Leases assume a consistent host clock and a local filesystem. Do
not enable asynchronous mode on Render until a worker can access the exact
same persistent database; separate services do not automatically share files.
The Docker image contains the worker CLI but does not start it automatically.

Review queue shows pending job status while manual review remains available.
AI quality reports queue state and recent jobs (no lease tokens or ticket
text). Operator-scoped GET /v2/cases/{key}/shadow-job exposes job metadata;
report-scoped GET /v2/jobs/shadow exposes counts. The existing shadow endpoint
returns 404 until a prediction exists. Synchronous mode is unchanged.

## Verified experiment

```sh
python worker_benchmark.py --cases 1000 --workers 4
```

A fresh local database, four separate worker processes, 1,000 synthetic jobs:
1,000 succeeded, 1,000 attempts, 1,000 unique prediction records, zero queued,
running or dead jobs after drain; 1,000 cases still pending human review.
Enqueue 0.289 s, drain 0.970 s (including process startup), 1,030.9 jobs/sec,
SQLite integrity_check ok. Environment: Python 3.12.16, SQLite 3.55.0,
Linux x86_64, nine reported logical CPUs, unspecified quotas. No WAN, live
model, CRM, webhooks, human handling, or production throughput claim.

[Raw measured result](benchmarks/2026-12-19-worker-1000.json).

Automated fault injection covers atomic enqueue rollback, concurrent claims,
expired leases, stale completion, three-attempt retry exhaustion, manual review
during inference, legacy migration and a subprocess that exits after claiming
work, followed by CLI recovery. CI also executes a 100-job/4-process benchmark,
UI and scoped API tests, plus container worker smoke.

## Decisions and limitations

GO for optional same-host synthetic demo; NO-GO for distributed production.
No automatic dead-letter replay, lease heartbeat, worker supervisor, external
delivery, broker, tenant isolation or PostgreSQL implementation. Avoid enabling
async mode without a running worker. The earlier 10,000-case HTTP benchmark
used synchronous shadow inference and remains scoped to that code revision.
PostgreSQL row locking, migration of all tables, failover, multi-host worker
validation and real customer acceptance remain outstanding.
