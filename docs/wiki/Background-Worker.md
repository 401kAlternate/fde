# Durable background worker

[Home](Home.md) · [Repository](https://github.com/401kAlternate/fde)

Default inference is synchronous. Enable `RELAY_SHADOW_ASYNC=1` only when the intake process and worker share the same dedicated local SQLite file. Set the same `FDE_DB` for both; use the local API setup first.

```sh
python shadow_worker.py --db /path/to/relay.sqlite
# One polling/claim attempt:
python shadow_worker.py --db /path/to/relay.sqlite --once
```

A queued job is committed with the case. Claim under BEGIN IMMEDIATE, then compute outside the transaction. A unique fencing token and default 30-second lease prevent stale workers from publishing after a newer claim. Successful status and prediction commit together. Retry errors after 1 and 2 seconds; at three attempts the job is dead. A crash after claim can be recovered following lease expiry. Work may be computed more than once; completed prediction is fenced. No worker sends external notifications or approves cases.

Inspect job state in AI quality; operator GET /v2/cases/{key}/shadow-job or report GET /v2/jobs/shadow. Human review does not wait. No supervisor, lease heartbeat or automatic dead-letter replay exists.

```sh
python worker_benchmark.py --cases 1000 --workers 4
```

Recorded 1,000 jobs succeeded in 0.970 s drain, zero dead jobs, same-host four processes. Not a cloud or live model benchmark. See [worker design and raw evidence](https://github.com/401kAlternate/fde/blob/main/docs/background-worker.md).

