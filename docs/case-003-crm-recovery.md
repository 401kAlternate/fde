# FDE Project 003 — CRM integration outage recovery

**Delivery date:** 2026-12-21. **Customer:** synthetic support operations team; no real deployment or ROI claim. [Implementation scope and acceptance](https://github.com/401kAlternate/fde/issues/15).

## Discovery and contract

A support lead needs every resolved Relay case to appear exactly once in a downstream CRM. A receiver may commit before a response is lost, while a second operator may retry during an outage. The legacy adapter stored only a successful receipt and could repeat requests before that receipt was saved. Retry-safe recovery is preferable to automatic blind resubmission.

Proposed customer acceptance: preserve one local mapping per case, avoid duplicate receiver records in the drill, expose uncertain attempts, recover verified receipt/absence, and maintain an auditable record. The downstream system must support authoritative lookup by case ID and a stable unique external record ID. Durable receiver-side idempotency is still required for a real deployment; no exactly-once guarantee across systems.

## Implementation

```mermaid
flowchart TD
    R[Resolved case] --> L{Stored receipt?}
    L -->|Yes| S[Return existing ID]
    L -->|No| A[Record attempt in transaction]
    A --> W[CRM metadata upsert]
    W -->|Valid unique receipt| C[Atomically persist receipt and accepted attempt]
    W -->|Definitely not sent| B[Bounded retry allowed]
    W -->|Timeout / malformed / conflict / interrupted| U[Block retry]
    U --> H[Stop sender and verify receiver ledger]
    H -->|Received with verified ID| C2[Record accepted evidence and receipt]
    H -->|Verified absent| B
    H -->|Cannot verify| E[Leave blocked; escalate]
```

- `crm_sync.py`: serialize claims in SQLite, store attempt before transport, retain receipts, preserve old successful records, and commit accepted state with the receipt. Only case ID, category, and resolution timestamp are transmitted. No ticket body, resolution text, or credentials in the attempt history.
- `customer_app.py`: CRM workspace shows ready, verification-required, exhausted and synced records, attempt history, signed-in operator verification and explicit consent. Public sandbox still calls injected local mock transport only.
- Three total attempts, including verified absence and configuration failure. Timeouts, disconnects, HTTP errors, malformed/oversized responses and receipt conflicts are uncertain. A process crash leaves in_progress. Never clear those rows to retry.
- The existing shared operator-password gate is not individual identity. Evidence is a non-sensitive reference; attestation does not prove receiver truth.

## Live local fault drill

`python crm_recovery_demo.py` starts a test-only HTTP server bound to an ephemeral loopback port. The independent SQLite receiver intentionally does **not** deduplicate incoming records, making accidental repeated inserts detectable. It closes 20 connections after committing and 20 before committing. The operator is simulated by checking the authoritative receiver database after the failed request has returned, recording received or verified absent, and retrying only the absent cases.

| Metric | Actual result |
| --- | ---: |
| Resolved cases | 100 |
| Initially acknowledged | 60 |
| Initially persisted on receiver | 80 |
| Ambiguous attempts | 40 |
| Blind retries blocked (no HTTP requests) | 40 |
| Verified received, recovered without resending | 20 |
| Verified absent, safely retried | 20 |
| Final local mappings / receiver rows | 100 / 100 |
| Duplicate receiver rows | 0 |
| Total real loopback HTTP requests | 120 |
| Receipt replays requiring no HTTP | 100 |
| Durable operator reconciliation records | 40 |
| Drill assertions | 9/9 |
| Local SQLite integrity | ok |

Machine-readable actual run: [benchmark JSON](benchmarks/2026-12-21-crm-recovery.json). Duration is machine-specific, not a service-level guarantee.

```sh
python -m unittest discover -s tests -p 'test_crm*.py' -v
python crm_recovery_demo.py
python -m unittest discover -s tests -v
```

Concurrency regression holds one sender in-flight and submits eleven contenders: only the original transport executes. Other regressions cover lost receipts, stale verification, exhausted retry budget, invalid configuration, interrupted sender, invalid/duplicate external ID, backward-compatible stored receipts and operator attestation.

## Operator handover

1. Pause relevant senders; verify no old request can still commit. Read the receiver's authoritative ledger by Relay case ID/idempotency key. If unavailable or inconclusive, escalate; do not try again.
2. In the CRM workspace, select exact uncertain attempt, attest quiescence, enter non-sensitive verification reference and, if received, external ID. On verified absence only, allow a bounded retry.
3. Check record matching and history. Exhausted attempts require incident-owner review; no reset button.
4. At upgrade, first quiesce old integration workers and reconcile all previously unsynced cases against CRM. The old adapter never recorded attempts; an absent local receipt does **not** prove unsent. Do not start sending legacy unsynced records until the customer validates the cutover. Preserve existing successful mappings; investigate legacy external ID collisions separately.
5. Before actual production: validate provider upsert/lookup and durable idempotency contract; require individual operator identity/RBAC, tenant isolation, secret management, data retention and monitoring; exercise failure recovery in secure customer staging. SQLite is single-host only. The test-only HTTP transport is not production configuration.

**GO:** controlled synthetic rehearsal. **NO-GO:** live customer CRM until gating requirements and sign-off are met.
