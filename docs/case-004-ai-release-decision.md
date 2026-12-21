# FDE Project 004 — Customer AI quality gate and rollout decision

**Portfolio case | Sushant Gandhi | 21 December 2026 | AI-assisted independent engineering**

[Customer problem and acceptance issue #17](https://github.com/401kAlternate/fde/issues/17). The sponsor and examples are synthetic; the software, evaluation and tests are real. This case demonstrates forward deployed engineering (FDE): translating a customer workflow, risk and staffing constraint into a tested delivery decision, rather than promoting an AI model on a single aggregate metric.

## Discovery: why the customer would pay for this

A fictional support lead wants fewer incorrect category assignments, but mishandling billing or technical cases creates rework. Operations can expedite roughly 30% of cases while reviewing every ticket. The engineering lead wants a pause control, reproducible evidence, and a decision that does not automatically enable a model when an offline metric improves.

| Stakeholder | Proposed requirement | Acceptance evidence |
| --- | --- | --- |
| Support operations | Prioritize scarce expedited review slots without bypassing approval | Replay compares fixed 30% capacity with FIFO; every case still reviewed |
| Customer sponsor | No aggregate-metric-only go-live | 95% accuracy, 90% recall by class, minimum 15/class, no per-class recall regression on **both** sets |
| Engineering owner | Reproducibility and operational control | SHA-256 fixture verification, paired evidence, safe hold, tested shadow pause/resume |
| Security/privacy owner | Customer text stays local | No external calls, no user database input, JSON exports example IDs and metrics only |

The thresholds are proposed customer acceptance criteria, not a universal industry benchmark or actual customer agreement. The classifier was not changed or retuned for this exercise.

## Deliverable and workflow

```mermaid
flowchart TD
  D[Versioned synthetic fixtures] --> I[Verify hashes / exact overlap]
  I --> P[Paired incumbent and challenger predictions]
  P --> G[Accuracy, class recall, support and regression gate]
  P --> R[Priority replay at fixed review capacity]
  G --> H{All synthetic gates pass?}
  H -->|No| N[Hold shadow only; keep incumbent]
  H -->|Yes| S[Eligible for discussion of controlled shadow validation only]
  R --> B[Decision packet + operator queue plan]
  N --> B
  S --> B
  B --> O[Customer staging, independent labels and sign-off required]
```

- `release_gate.py` builds a deterministic, downloadable release packet. Both the older regression set and challenge are mandatory; fixture checksum, exact normalized overlap, malformed data, incompatible model outputs and insufficient support are checked. Invalid evidence fails rather than yielding an approval.
- In Relay, open **AI quality → FDE Project 004 — AI release decision**, change priority capacity, inspect paired errors and class metrics, and export a content-minimized JSON. This is an offline replay, never a live queue reorder or autonomous approval.
- At default 30%, slots are rounded down. Priority uses only inference-time attention (low evidence / close margin / standard), then disagreement with the incumbent, then smaller similarity margin and stable input order. Expected labels are used only to measure errors after the ranking. This policy was fixed before running the replay.
- Operational rollback: `RELAY_SHADOW_PAUSED=1` disables new shadow inference and enqueues (sync and async paths) while preserving rule-based case intake, human review and resolution. New disabled predictions are explicitly marked paused, and existing jobs are retained without claiming; existing evidence stays intact. When the process is unpaused, previously queued work may resume. Tickets entered while paused are **not** automatically backfilled.

## Actual results — the proposed release gate is not met

| Dataset | Cases | Incumbent | Candidate | Corrected errors | New errors | Gate |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Regression v1 | 60 | 40/60 (66.7%) | 56/60 (93.3%) | 19 | 3 | HOLD |
| Challenge v2 | 45 | 19/45 (42.2%) | 38/45 (84.4%) | 22 | 3 | HOLD |

The 105 synthetic examples include 35 per category across both sets. On the harder set, candidate recall is 80% billing, 93.3% technical, 80% general. General also regresses relative to incumbent class recall; aggregate improvement does not cancel this. No production promotion.

### Capacity replay (default 30%)

| Dataset | Expedited slots | Candidate errors | FIFO captured | Priority captured | Errors remaining outside priority | Total human reviews |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Regression v1 | 18 | 4 | 1 | 3 | 1 | 60 |
| Challenge v2 | 13 | 7 | 3 | 5 | 2 | 45 |

At the same 31 expedited slots, the heuristic caught **8 of 11 candidate errors vs 4 of 11** under fixture-order FIFO. Three candidate errors were still outside priority. This is a small, artificial, class-ordered synthetic baseline, not actual customer arrival order, calibrated confidence, measured SLA, or saved staffing hours. Do not optimize staffing based on these results alone. All 105 examples still require human review. The synthetic sets are public and authored by the same AI-assisted author, not independent/blinded or representative.

[Machine-readable execution evidence](benchmarks/2026-12-21-ai-release-decision.json).

## Reproduce, inspect, and prove the operational pause

```sh
python release_gate.py
python release_gate.py --review-capacity 50
python release_gate.py --require-pass  # expected exit 2: proposed synthetic gate NOT met
python -m unittest discover -s tests -p test_release_gate.py -v
python -m unittest discover -s tests -v
```

The nine focused tests validate paired results, every integer review capacity (0 through 100), priority invariance to changed labels, missing/tampered/overlapping files, invalid model output, class support/regression, synthetic-pass non-promotion, offline behavior, and pause/resume with durable queue preservation. The UI regression exercises the hold decision, capacity and export. In a local Compose demo, set the environment variable and recreate both services (do not remove the database volume):

```sh
RELAY_SHADOW_PAUSED=1 docker compose up -d --build --force-recreate
# Review pending cases manually; verify historical queue and paused prediction rows.
RELAY_SHADOW_PAUSED=0 docker compose up -d --force-recreate
```

For independent API/UI/worker processes, quiesce and stop older processes before restarting each with the same flag. A process that has already claimed work is not magically interrupted by an environment change; inspect in-flight leases and preserve receipts. This is an operational shadow pause, not a distributed feature flag or full live-LLM kill switch.

## Delivery and production handover

| Stage | Entry / required evidence | Decision |
| --- | --- | --- |
| Offline synthetic | Reproduce all gate checks; record failures not just gains | Delivered; HOLD |
| Authorized shadow | Agree data access and independent labeling; freeze a representative holdout, review service performance and error slices; no routing changes | Not performed |
| Controlled staging | Pass agreed risk/quality gates; measure review load, latency, provider cost, failure modes and rollback rehearsal; obtain security review and UAT | Not performed |
| Customer rollout | Written sponsor approval, tenant isolation, identity and observability, data retention, change-control and rollback runbook | NO-GO |

Resume shadow inference only after the incident owner accepts the fix and reconciles retained work. No autonomy or production release is implied by the synthetic gate—even if it passes. This delivers an evidence-based decision, not evidence of actual customer savings or a production deployment.

**Recruiter talking point:** I converted a proposed customer AI rollout into verifiable acceptance gates, paired error analysis and a capacity-aware human workflow, and implemented a tested operational pause that preserves the incumbent lifecycle.
