# Relay operator runbook

This runbook is for a **local synthetic single-organization pilot**, not production. For first launch, see [Getting started](getting-started.md).

## Processes and configuration

Run the Streamlit workspace locally with Python 3.12 or Compose. If API access is needed, run FastAPI v2 in the same working directory (or configure the shared database path explicitly). The provided Compose config starts both services and publishes only loopback ports.

| Environment variable | Purpose and default |
|---|---|
| FDE_DB | SQLite file path. Default tickets.sqlite; Compose uses /data/tickets.sqlite. Never point concurrent services on different machines at one network-mounted SQLite file. |
| FDE_API_TOKEN | Admin bearer token; API fails closed when no roles are configured. Set a strong unique value outside the local disposable example. |
| FDE_INTAKE_TOKEN / FDE_OPERATOR_TOKEN / FDE_REPORT_TOKEN | Optional separate scoped tokens. Never assign identical tokens to different roles. |
| RELAY_OPERATOR_PASSWORD | Optional shared browser access gate. Not identity or tenant isolation. |
| RELAY_SHADOW_ASYNC | Default 0; set to 1 to queue shadow inference rather than running it synchronously. Start the worker against the same database. |
| OPENAI_API_KEY / OPENAI_MODEL | Optional live suggestion provider. Requires browser sign-in and per-ticket operator consent. Leave unset for offline demo. |
| RELAY_WEBHOOK_URL | Optional trusted HTTPS notification receiver. Requires browser sign-in and explicit consent. |
| RELAY_CRM_URL / RELAY_CRM_TOKEN | Optional trusted HTTPS CRM endpoint and bearer token. Sends resolved metadata only. Requires browser sign-in and consent. |

All credentials belong in the process environment or a secret store. Compose is a deliberately isolated demo configuration: it forwards only FDE_DB and the demo API token, not live integration credentials. Do not add external integrations to a public or shared demo. SQLite stores case content in plaintext. Do not handle real customer data.

## Daily checks

- Confirm workspace at localhost:8501 and API /health (if enabled). The health endpoint is a process liveness response, not a database readiness or end-to-end acceptance probe.
- Run Overview → Run isolated acceptance demo or `python demo_scenario.py` to exercise the local synthetic acceptance workflow, without changing current records.
- Inspect pending, routed and resolved case counts. Review AI quality; the frozen candidate misses the release target. Human approval is required.
- Inspect Escalations; scanning is manual and uses the current SLA target.
- Inspect notification receipts and CRM records. For ambiguous sends, verify receiver evidence and ensure the previous sender is stopped before recording reconciliation. Never blindly retry uncertainty.
- When async mode is enabled, inspect queued/running/dead jobs from AI quality or report-scoped /v2/jobs/shadow. Start `python shadow_worker.py` with the same FDE_DB on the same host. Workers do not send notifications.

## Troubleshooting

401/403: check API credentials and role scope. 503: check missing or duplicate role tokens. Duplicate intake: preserve the same Idempotency-Key and exact message on retries; a different message returns 409. Worker stuck: expired leases are reclaimable; retries stop after three attempts. Unknown notification: follow the [reconciliation protocol](reliability.md), not a blind repeat. CRM errors: check trusted endpoint, credentials and receiver idempotency. Missing or stale workspace data: confirm both processes use the same local database file.

## Persistence and recovery

For a stopped disposable demo, preserve its SQLite database and any associated WAL files if copying. Prefer SQLite's online backup API while services are running; never copy only the active main file as a complete backup. A restore drill, measured recovery objectives, production monitoring, tenant isolation and multi-host storage remain pending. Ordinary Compose down retains its volume. Only deliberately remove the demo volume if no data is needed.

## Field deployment decision

Read the [pilot protocol](pilot-protocol.md) and [production limitations](../README.md#production-readiness-and-limitations). A real deployment needs authorized representative data, privacy/security review, real receiver tests, independent identity and customer acceptance. Do not claim the synthetic results are production performance.

## Legacy CLI

`app.py` and v1 API remain available for the original separate toy ticket queue. They do not drive the v2 workspace. For example: `python app.py evaluate evaluation.csv`.
