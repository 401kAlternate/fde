# Customer integration: retry-safe case intake

## Problem and design

An integration can time out after Relay commits a case but before receiving its reply. Automatically repeating the old POST creates a second ticket, a second audit entry and an unnecessary shadow job. CRM connectors commonly retry on transport failures.

Send a stable, opaque external event identifier as the optional `Idempotency-Key` HTTP header on `POST /v2/cases`. Use 1–120 ASCII letters, digits, dot, underscore, colon or hyphen; start with a letter or digit. Scope it by source (e.g. crm:case-created:42). Never use customer personal information as a key.

- New key: 201 and the newly created case snapshot.
- Same key, exactly the same message: 201 and the original snapshot, even if human review or resolution happened meanwhile.
- Same key, different message: 409; no side effects. Do not automatically retry 409.
- No key: the legacy behavior, a new independent case per request.
- GET /v2/cases/{id} with operator scope retrieves current status. Intake scope cannot query arbitrary cases.

The receipt and case, one audit event, and shadow prediction/job share a database transaction. BEGIN IMMEDIATE serializes concurrent keyed writes; failures roll back the receipt. SQLite schema v3 adds a receipt table without discarding v2 records. Original responses are retained to allow replay after process restart; receipt keys are global to the single-organization pilot. No expiry or deletion workflow is implemented. Retention, tenant isolation and credential-specific source namespace are prerequisites for a multi-tenant product. The receipt stores a duplicate of the original ticket payload; use synthetic data only. This is exactly-one recorded intake *for a retained key*, not exactly-once network delivery.

## Reproduce locally

Set FDE_API_TOKEN securely and start the API as described in the README. These commands assume a disposable, empty local database.

```sh
curl -sS -X POST http://127.0.0.1:8000/v2/cases \
  -H "Authorization: Bearer $FDE_API_TOKEN" \
  -H 'Content-Type: application/json' \
  -H 'Idempotency-Key: demo-crm-42' -d '{"message":"refund"}'
```

Repeat the same call and compare IDs. Then change the message while preserving the key and observe HTTP 409. Inspect /v2/metrics with admin/report scope; with the clean database it has one pending case.

Run `python -m unittest discover -s tests -p test_intake_retries.py -v`. Tests cover 12 concurrent retries, replay after resolution, conflict and scoped authorization, rollback after injected enqueue failure, unkeyed behavior and v2 migration. CI additionally exercises replay and conflict against the Docker API. This is a synthetic connector acceptance exercise; no third-party CRM connection was tested.
