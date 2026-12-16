# FDE case 001 — Support operations deployment

## Customer discovery (simulated)
Sponsor: support director; users: 15 agents; assumed 10,000 monthly tickets. Current triage 5 minutes, target 2 minutes. Constraints: human approval, minimum data disclosure, no production customer data in public demo. These are assumptions, not interview findings.

## Solution and deployment
Single-organization Streamlit workspace, FastAPI lifecycle, SQLite, deterministic baseline with optional consent-gated AI, transactional outbox, manual SLA escalation, scoped API tokens, webhook and CRM adapters. Docker API verified in CI; Render acceptance outstanding. External transports injected in acceptance test.

## Actual engineering evidence
CI https://github.com/401kAlternate/fde/actions/runs/49529990930 : 29 tests passed, synthetic three-case customer journey passed, Docker smoke passed. Serial local SQLite benchmark: 100 cases in 0.362729 seconds, 275.69 cases/s, median 3.219 ms, p95 5.443 ms. No network, AI, concurrent workload or human handling time included. Existing classification fixture: 9/10, below proposed 95% threshold; not representative.

## Economics (hypothesis)
10,000 * (5-2)/60 = 500 hours/month; at INR 500/hour gross INR 250,000; assumed operating cost INR 25,000; net INR 225,000/month. Capacity value, not realized cash savings.

## Acceptance decision
GO for controlled synthetic demonstration. NO-GO for production customer rollout: classification target not met, representative data absent, live integration and Render not verified, individual identity and tenant isolation absent, interrupted delivery recovery not validated against a live receiver, adoption and savings unmeasured.

## Next field experiment
Recruit a consenting support lead; collect de-identified representative labeled cases, freeze holdout and acceptance thresholds before tuning, measure paired manual and assisted handling times, review errors and security, validate staging CRM/webhook receipts and restart persistence. Sponsor signs off before production. No real sponsor recruited.

## Field-to-product
Generalize permission scopes, durable integration receipts and reconciliation, configurable SLA policy, and evaluation harness. Keep customer-specific mappings separate.

## Interview defense
Explain why the pilot is not production-ready; demonstrate the three-case journey, reproduce benchmark, discuss Docker regression and idempotency limits. Describe AI-assisted contribution accurately. Do not claim real deployment or customer ROI.
