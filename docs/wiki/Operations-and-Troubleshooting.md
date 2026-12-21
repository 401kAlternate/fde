# Operations and troubleshooting

[Home](Home.md) · [Repository](https://github.com/401kAlternate/fde)

| Symptom | Check / response |
|---|---|
| Page not reachable | Process running, correct local port, no conflicting application |
| HTTP 401/403/503 | Bearer token, matching role scope, missing/conflicting role settings |
| 409 on repeated intake | Exact same message/key required; do not retry conflict |
| UI/API show different cases | Both must resolve FDE_DB to one local file |
| Worker queued for too long | Verify same DB, worker running; inspect expired leases/dead jobs |
| Notification unknown/in progress | Stop sender and check authoritative receiver before reconciliation |
| Shadow missing | Check pending async job, model status; keep human approval |
| Missing Streamlit imports | Install both requirements files in the active venv |

Run health checks and inspect case counts, pending reviews, outbox and SLA breaches. GET /health proves liveness only, not database readiness. Escalation scans are manual. Prefer SQLite online backup while active; never copy only the main DB file when WAL writes are active. Do not downgrade a newer schema manually. Ordinary Compose down retains data; removing volumes deletes disposable data.

Create an incident log: timestamp, affected commit, impact, non-sensitive reproduction, observed states, mitigation and follow-up test. See [runbook](https://github.com/401kAlternate/fde/blob/main/docs/runbook.md) and [reliability](https://github.com/401kAlternate/fde/blob/main/docs/reliability.md).

