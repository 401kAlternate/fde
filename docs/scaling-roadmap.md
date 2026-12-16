# Relay scaling roadmap — FDE Case 001

Baseline: 29 passing tests; 100 serial SQLite lifecycles in 0.363 seconds; 9/10 synthetic classification examples. Evidence: https://github.com/401kAlternate/fde/actions/runs/49529990930

## V2 — Reliability and evaluation
Freeze a representative labeled holdout before tuning. Target >=95% classification accuracy, report per-class recall and sample size. Local ambiguous-delivery and interrupted-sender reconciliation implemented; validate against an idempotent staging receiver before promotion. Persist AI provenance without secrets or unnecessary personal data.

## V3 — Scale
Migrate to PostgreSQL with versioned migrations; introduce durable workers and bounded retries. Proposed benchmark: 10,000 synthetic cases, 20 concurrent clients, p95 API latency under 500 ms, zero lost committed cases. Record hardware, workload, errors and resource consumption. Targets are provisional, not achieved industry standards.

## V4 — Enterprise deployment
Individual identity, tenant isolation, role authorization, secret rotation, backup restore, observability and staging acceptance. Verify cross-tenant denial and recovery after restart.

## V5 — Customer proof
Recruit consenting sponsor, establish baseline, measure paired handling times and classification quality, validate live integrations and adoption, obtain acceptance. Do not claim projected capacity value as actual savings.

## Resume evidence gate
Only promote a milestone to achieved after reproducible test results or customer evidence. Keep one flagship repository. No personal contact details in public repository.
