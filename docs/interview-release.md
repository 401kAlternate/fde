# Relay interview release

## Demonstration (15 minutes)
Configure synthetic pilot; load three cases; approve and assign; resolve; inspect escalation, notification, CRM, audit and AI quality workspaces; explain SLA and scenario economics. External integrations require trusted configured endpoints and operator consent. Never use real customer data in public demo.

## Deployment acceptance
On Render use start command streamlit run dashboard.py --server.address 0.0.0.0 --server.port $PORT. Set operator password securely; use persistent storage for FDE_DB where available. Verify deployed commit, restart persistence, all twelve screens, and record screenshots and errors. Separate API service does not share SQLite automatically. Live acceptance remains unverified.

## Technical defense
- Worker recovery: opt-in async shadow inference uses transactional enqueue, lease fencing and bounded retry. A replaced worker's computation cannot overwrite the persisted prediction. No exactly-once computation or external delivery claim.
- Capacity evidence: explain the real loopback HTTP benchmark, transactional core SQLite migration, WAL caveats, concurrent conflict behavior and the difference between local measurements and live production performance.
- Why shadow mode? The separately trained offline candidate improves on synthetic challenges but misses the quality gate. Keep the incumbent default and preserve human approval while gathering customer evidence.
- Why SQLite? Low-complexity single-operator pilot; migrate to PostgreSQL for concurrent multi-tenant production.
- Why human review? Classification errors can misroute customer issues.
- Why transactional outbox? Resolution and notification creation commit together; external delivery is separate.
- Exactly once? Not guaranteed; receiver must honor idempotency keys. Ambiguous or interrupted attempts block retries until the operator verifies the receiver's record and sender quiescence, with a transactionally recorded reconciliation reference. Not yet verified against a live receiver.
- Security? Scoped service tokens, optional browser password; not individual identity or tenant isolation.
- ROI? Scenario assumptions only; measure baseline and assisted handling time in a real pilot.
- Failure story? Docker omitted lifecycle.py; CI logs isolated the import error, packaging fixed and full container lifecycle smoke test added.

## Evidence
Run python -m unittest discover -s tests -v and python pilot_benchmark.py --cases 100. Benchmark is serial local SQLite, not a production load test. Synthetic acceptance uses injected transports, not live integrations.

## Candidate positioning
Marketing operations professional transitioning to forward deployed engineering through an AI-assisted support operations portfolio. Explain personal contribution accurately: requirements, customer workflow design, testing and AI-assisted implementation; do not claim unaided authorship or production customer outcomes.
