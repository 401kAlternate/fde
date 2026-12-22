# Relay | Forward deployed engineering portfolio

Sushant Gandhi is a customer-operations professional transitioning to FDE through an AI-assisted, independently developed synthetic support-operations case. The project shows customer discovery, technical delivery, risk decisions and measurable test evidence—not a paid deployment.

**Candidate:** Sushant Gandhi · MCA · customer-operations background · open to associate/junior FDE and AI solutions roles in India or remote from India. [Email Sushant](mailto:sushantgandhi18k@gmail.com) · [15-minute working session](hiring-review.md) · [No-install execution snapshot](recruiter-evidence.md) · [Open the live recruiter sandbox](https://fde-ctox.onrender.com/).

## Four FDE delivery cases

| Case | Customer requirement | Delivered evidence |
|---|---|---|
| [001 — Support operations](case-001-customer-deployment.md) | Convert operational intake into an accountable workflow | Human review, lifecycle, mock integrations, audit |
| [002 — Backlog migration](case-002-backlog-migration.md) | Recover interrupted source-system cutover without duplicate cases | 1,000 input rows, 900 unique, 18 lost receipts recovered |
| [003 — CRM outage](case-003-crm-recovery.md) | Recover externally ambiguous writes | 100 matching records, 40 blind retries blocked, zero duplicates |
| [004 — AI rollout decision](case-004-ai-release-decision.md) | Avoid promoting a weak classifier and prioritize scarce human review | 105 paired examples: 41 corrected errors, 6 new errors, synthetic HOLD; tested shadow pause |

Each case is an independent synthetic customer scenario with real software and tests. [GitHub Projects](https://github.com/401kAlternate/fde/projects) contains the delivery work; [CI](https://github.com/401kAlternate/fde/actions/workflows/ci.yml) contains regression evidence.

## Recruiter fast path

1. [Open the live recruiter sandbox](https://fde-ctox.onrender.com/) and select **Run isolated acceptance demo** (no account; Render may need to wake up).
2. [Read the recorded 4/4 engineering case results](recruiter-evidence.md). The AI quality gate failed, so the chosen release decision is HOLD.
3. Run `python -m pip install -r requirements-api.txt` and `python recruiter_check.py` from the repository root. No external credentials are needed. The first loopback setup may take a moment.
4. Use the [interview scorecard](hiring-review.md#15-minute-working-session) to evaluate the candidate directly.

## Start here in five minutes

1. Read the [customer case and acceptance decision](case-001-customer-deployment.md).
2. Walk through the [interview demo](interview-release.md): load three cases, approve and assign, escalate and resolve, reconcile notification/CRM mocks, inspect the audit trail.
3. Show the [AI evaluation](shadow-classifier.md): incumbent 19/45 vs. shadow candidate 38/45 on a frozen synthetic challenge. Neither meets the release target; keep human approval.
4. Show the [capacity report](capacity-benchmark.md) and [worker recovery](background-worker.md): 10,000 local synthetic case lifecycles via 30,000 loopback HTTP requests, p95 90.8 ms; four local worker processes drained 1,000 jobs with no dead jobs.
5. Explain the [retry-safe intake contract](intake-retries.md): why the integration must preserve a request identifier across retries and why retry receipts and jobs must commit atomically.

## Live coding assessment

[Customer SLA-change lab](interview-lab.md): execute a six-case 24-hour versus 8-hour policy comparison, demonstrate repeat-safe escalation, then ask the candidate to implement an optional warning policy. No credentials, account or dependencies needed with Python 3.12. The extension is intentionally left to the candidate, not claimed as completed interview performance.

## Engineering evidence and decision

- [123-test CI, December 22](https://github.com/401kAlternate/fde/actions/runs/51013936786) verified 123 automated tests, all four recruiter cases, the six-check SLA rehearsal and full-stack smoke on PR #20 head `92c432f`; merged to main. [One-ticket hosted workflow and two-tab isolation](hosted-demo.md#follow-up-live-acceptance-december-22-2026) separately passed at deployed commit `fde93afed533`.
- [116-test CI, December 22](https://github.com/401kAlternate/fde/actions/runs/51006509144) verified 116 automated tests, all four recruiter cases, and the Docker full-stack smoke on PR #19 head `edae8f5`; merged to main. [Public browser smoke check](hosted-demo.md#open-the-public-application) is separately documented.
- [CI run 50790677644](https://github.com/401kAlternate/fde/actions/runs/50790677644) verified **110 automated tests** on main commit `232a939` (December 21, 2026), including the isolated acceptance walkthrough, worker and concurrent HTTP smoke checks, container smoke and full-stack Docker Compose smoke. This is CI evidence, not public-host or customer acceptance.
- Python, FastAPI, Streamlit, SQLite/WAL, scoped REST credentials, Docker, GitHub Actions, outbox, human decision provenance, shadow-mode evaluation, transactional job queue and lease fencing.
- 12 browser workspaces; local single-organization pilot, optional external LLM suggestions with explicit operator consent, mocked integration transports.
- GO for controlled synthetic demonstration. NO-GO for production: representative evaluation, real customer acceptance, live integrations, individual identity, tenant isolation, PostgreSQL/multi-host storage and comprehensive hosted load, security and failure-mode validation are outstanding. No measured customer savings or production availability claim.

The strongest interview conversation is why each design trade-off was made, how a failure was tested, and when customer evidence would justify scaling. Describe the AI-assisted nature of the development honestly.
