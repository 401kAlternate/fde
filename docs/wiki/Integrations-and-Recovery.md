# Notifications, CRM and reconciliation

[Home](Home.md) · [Repository](https://github.com/401kAlternate/fde)

Resolution creates a transactional outbox record. An operator initiates delivery and a durable attempt is written before network I/O. The case ID serves as recipient idempotency key; receipt and actual receiver behavior must be verified separately.

| Notification state | Action |
|---|---|
| accepted | Never resend |
| not_sent | Retry within three-attempt budget |
| unknown / legacy failed | Block retries; reconcile |
| in_progress | Stop/verify completion of prior sender, then reconcile |

If the response is lost, do not assume nothing was delivered. Check the authoritative receiver by key after all relevant senders are quiescent. If verified received, record accepted; if absence is verified, record not_sent; otherwise leave unresolved and escalate. Enter a non-sensitive reference and attestation. Reconciliation does not reset the retry budget.

CRM sync accepts resolved cases only, transmits case ID/category/resolved timestamp (not original message), and expects an external ID. It stores successful local receipts and reuses existing receipts; parallel or interrupted remote calls still need receiver-enforced idempotency. Both live adapters require configured trusted HTTPS endpoints and browser operator consent. In public mode use mock receivers only.

See [reliability runbook](https://github.com/401kAlternate/fde/blob/main/docs/reliability.md), [delivery.py](https://github.com/401kAlternate/fde/blob/main/delivery.py) and [crm_sync.py](https://github.com/401kAlternate/fde/blob/main/crm_sync.py).

