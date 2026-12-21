# REST API and idempotency

[Home](Home.md) · [Repository](https://github.com/401kAlternate/fde)

## Authenticate and use v2

Swagger: http://localhost:8000/docs. Configure unique environment tokens for admin (`FDE_API_TOKEN`), intake, operator and report. Missing configuration fails closed. Admin can perform all operations; scoped roles cannot substitute for each other.

| Method and route | Scope / payload |
|---|---|
| GET /health | Public liveness only |
| POST /v2/cases | Intake; JSON message; optional Idempotency-Key |
| GET /v2/cases and /v2/cases/{key} | Operator; list or lookup |
| POST /v2/cases/{key}/approve | Operator; category and owner |
| POST /v2/cases/{key}/resolve | Operator; resolution |
| GET /v2/cases/{key}/shadow and /shadow-job | Operator; advisory result or job metadata |
| GET /v2/metrics and /v2/jobs/shadow | Report; aggregate state |

```sh
curl -sS -X POST http://127.0.0.1:8000/v2/cases \
  -H "Authorization: Bearer $FDE_API_TOKEN" \
  -H 'Content-Type: application/json' \
  -H 'Idempotency-Key: crm:synthetic:42' -d '{"message":"refund"}'
```

Repeat exactly: HTTP 201 and original snapshot, not an extra case. Change message with same key: 409, no retry. Use 1–120 allowed ASCII characters, starting with alphanumeric; no personal data in keys. Without a key every POST creates a case. Get current state via operator GET; the replay is the original receipt. Twelve concurrent retries were tested to produce one case and job. Keys are global and retained indefinitely in this single-organization pilot, not tenant-scoped.

See [retry contract](https://github.com/401kAlternate/fde/blob/main/docs/intake-retries.md), [API source](https://github.com/401kAlternate/fde/blob/main/api.py) and [test suite](https://github.com/401kAlternate/fde/blob/main/tests).

