# Security and data boundaries

[Home](Home.md) · [Repository](https://github.com/401kAlternate/fde)

Relay is a synthetic pilot. Do not use customer data. Separate secrets from source; do not commit database files or credentials.

| Control | Implemented boundary | Remaining work |
|---|---|---|
| API access | Scoped bearer tokens, fail-closed configuration | Individual identity, rotation and authorization policy |
| Browser access | Optional shared password in local mode | SSO/RBAC and tenant-level isolation |
| Data | Local SQLite; original messages stored in plaintext | Encryption, retention, deletion and backups |
| Public sandbox | Session-local temporary storage and preset data | Production tenant isolation, abuse prevention and monitoring |
| Outbound requests | Consent path, configured trusted HTTPS, mocks by default | Endpoint governance and live security acceptance |
| Audit | Persisted lifecycle and reconciliation records | Tamper-resistant audit and operational alerting |

Use only synthetic staging payloads and authorized destinations. Store environment secrets using the host secret store; never copy them into docs/issues. API example tokens are local-only. Do not share live provider keys or customer records when reporting bugs. See [security policy](https://github.com/401kAlternate/fde/blob/main/SECURITY.md) and [runbook](https://github.com/401kAlternate/fde/blob/main/docs/runbook.md).

**Release decision:** no production customer rollout, no security certification.

