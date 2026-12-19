# Relay scaling roadmap — FDE Case 001

Baseline: 29 passing tests; 100 serial SQLite lifecycles in 0.363 seconds; 9/10 synthetic classification examples. Evidence: https://github.com/401kAlternate/fde/actions/runs/49529990930

## V2 — Reliability and evaluation
A frozen 60-example synthetic challenge and per-class metrics are implemented; the unchanged rules miss the proposed 95% accuracy and 90% per-class recall gate. A separately fitted offline shadow candidate improves both synthetic comparisons but misses the release gate. Obtain a new independently labeled representative holdout before promotion; validate the live model. Local ambiguous-delivery and interrupted-sender reconciliation implemented; validate against an idempotent staging receiver before promotion. Completed AI suggestion metadata and human decision linkage are now persisted in SQLite without duplicating ticket text or storing API secrets. Validate privacy controls before customer use.

## V3 — Scale
Core SQLite schema now migrates transactionally to version 1, using local WAL where available and indexes. Optional durable same-host shadow worker implemented with transactional enqueue, leases, fencing and bounded retries (1,000/1,000 jobs in four local processes). PostgreSQL migration and multi-host workers remain next-stage work. Proposed benchmark: 10,000 synthetic cases, 20 concurrent clients, p95 API latency under 500 ms, zero lost committed cases. Record hardware, workload, errors and resource consumption. Local SQLite capacity benchmark passed: 10,000/10,000 cases, 30,000 requests, 20 clients, p95 90.8 ms, zero lost acknowledgments. This is a local single-process result, not PostgreSQL or customer infrastructure capacity. Targets are provisional, not industry standards.

## V4 — Enterprise deployment
Individual identity, tenant isolation, role authorization, secret rotation, backup restore, observability and staging acceptance. Verify cross-tenant denial and recovery after restart.

## V5 — Customer proof
Recruit consenting sponsor, establish baseline, measure paired handling times and classification quality, validate live integrations and adoption, obtain acceptance. Do not claim projected capacity value as actual savings.

## Resume evidence gate
Only promote a milestone to achieved after reproducible test results or customer evidence. Keep one flagship repository. No personal contact details in public repository.
