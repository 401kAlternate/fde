# Reliability and recovery

Proposed pilot SLOs (not measured): 99% successful local classification, p95 rule latency below 100 ms, 100% human approval before external routing. Optional AI requests retry once on transient failures, then fall back to deterministic rules. Each provider attempt may incur charges and has a 30-second network timeout; the fallback is not an overall deadline guarantee. Logs contain source, attempt count and latency, not ticket text. Configure logging collection before production. Monitor fallback rate, accuracy, API spend and review backlog. On degradation disable AI suggestions, retain rule workflow and investigate. No live availability claim.

## Notification delivery recovery (2026-12-16)

A committed resolution creates an outbox row in the same SQLite transaction. The operator explicitly initiates delivery; the attempt is recorded before network I/O. The case ID is sent as the idempotency key.

| Status | Meaning | Next action |
| --- | --- | --- |
| accepted | The receiver returned success or its authoritative record was verified | Do not send again |
| not_sent | Transport certified no request was attempted, or operator verified absence | Retry only within the three-attempt budget |
| unknown | Transport exception, including timeout or HTTP error | Block retry and reconcile |
| in_progress | Sender has not finalized the attempt; may still be running | Block retry and reconcile after stopping the sender |
| failed | Legacy ambiguous failure | Treat as unknown |

**Recovery procedure:** stop or confirm completion of all relevant senders (including any other service instances), then look up the case ID/idempotency key in the receiver's authoritative record. If absence cannot be established, leave the attempt unresolved and escalate to the integration owner. Only then sign in to the Notifications workspace, select the exact attempt, attest the check, enter a non-sensitive reference, and record the verified outcome. Received becomes accepted; verified absent becomes not_sent. The original status, outcome, reference and timestamp are stored atomically in a separate reconciliation history. A stale submission is rejected and reconciliation does not reset the retry budget.

The UI attestation cannot prove sender quiescence or receiver truth; the operator must validate them. A receiver must implement durable idempotency; Relay does not guarantee exactly-once processing. Legacy failures are deliberately conservative. Reconciliation history is not an immutable security audit. There is no automated worker yet. Test transports are synthetic, not a live staging receiver.

Run `python -m unittest discover -s tests -p test_delivery.py -v`. The scenarios cover loss of response after receiver acceptance, timeout before receipt, interruption after durable attempt creation, concurrent duplicate submission, legacy failure, bounded retries and invalid/stale verification. The UI test exercises operator attestation and resulting history.

## CRM synchronization recovery (2026-12-21)

See [FDE Project 003](case-003-crm-recovery.md) for the durable CRM attempt ledger, three-attempt budget, verified-receiver recovery path, 100-case loopback fault drill, and the mandatory reconciliation of legacy unsynced records before a live cutover.
