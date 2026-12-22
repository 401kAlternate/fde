# Relay interview release

For a recruiter-first assessment, start with the [hiring review](hiring-review.md) and [recorded 4/4 case walkthrough](recruiter-evidence.md). Run `python recruiter_check.py` after installing `requirements-api.txt` to reproduce the four cases without the browser UI.

## Demonstration (15 minutes)
Configure synthetic pilot; load three cases; approve and assign; resolve; inspect escalation, notification, CRM, audit and AI quality workspaces; explain SLA and scenario economics. External integrations require trusted configured endpoints and operator consent. Never use real customer data in public demo.

## Deployment acceptance
For the public recruiter sandbox, [Open the live recruiter sandbox](https://fde-ctox.onrender.com/) and follow [hosted-demo.md](hosted-demo.md): the public mode is credential-free, session-local, synthetic and deliberately disposable. Verify the real URL, deployed commit, navigation, mock receipts and independent session isolation before claiming hosted acceptance. Do not use production customer data or configure live providers for this public sandbox. For a separate private local pilot, follow the [runbook](runbook.md) and validate durability separately; an optional shared password is not individual identity. Separate API services cannot share SQLite automatically. Initial public browser smoke check passed on December 22 at displayed commit `1c119f77b7db`. The [follow-up live check](hosted-demo.md#follow-up-live-acceptance-december-22-2026) at `fde93afed533` verified a manual synthetic ticket from intake to mock integration receipts and two session reset isolation in separate tabs of one browser. Broader hosted failure-mode/security/load testing and production acceptance are outstanding.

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
