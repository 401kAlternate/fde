# Hiring review — Sushant Gandhi | Forward Deployed Engineering

**Recruitment contact:** [sushantgandhi18k@gmail.com](mailto:sushantgandhi18k@gmail.com) · [GitHub](https://github.com/401kAlternate) · [Open the live recruiter sandbox](https://fde-ctox.onrender.com/)

**Role target:** Associate / Junior FDE, Applied AI Engineer, AI Solutions Engineer. Based in India; remote preferred, open to relocation within India.

**Background:** Master of Computer Applications (MCA); customer operations, lifecycle automation, analytics and stakeholder communication. Relay is an independent AI-assisted engineering portfolio, not previous professional software-engineering employment or a client deployment.

## Decision evidence in 60 seconds

| What a hiring team needs | Evidence to inspect |
|---|---|
| Can translate business requirements into scope | [Customer discovery, acceptance and implementation](case-001-customer-deployment.md) |
| Can integrate systems and migrate imperfect data | [1,000-row local HTTP cutover, 900 unique cases](case-002-backlog-migration.md) |
| Can debug and recover safely | [CRM outage exercise: 100 matching records, 0 duplicates](case-003-crm-recovery.md) |
| Can evaluate an AI deployment and say no | [105 paired examples, shadow-only HOLD](case-004-ai-release-decision.md) |
| Can make engineering work reproducible | [4/4 case exercises recorded](recruiter-evidence.md) and [123-test CI, December 22](https://github.com/401kAlternate/fde/actions/runs/51013936786) |
| Can explain a scaling and handover path | [Scaling roadmap](scaling-roadmap.md), [operator runbook](runbook.md), [system architecture](../README.md#architecture) |

The verified December 22 CI run passed 123 tests, four case exercises and the six-check interview rehearsal on PR #20 before merge. The [public browser follow-up](hosted-demo.md#follow-up-live-acceptance-december-22-2026) separately verified one manually completed synthetic ticket, mock notification and CRM receipts, audit and two-tab reset isolation. Neither establishes production readiness. The synthetic AI quality gate was not met; the system keeps human approval and denies production promotion.

## 15-minute working session

This is a proposed interview format, **not a completed independent candidate assessment**. Interviewers should ask Sushant to operate the system, inspect code and explain personal contribution in his own words.

| Time | Prompt and live work | Expected observable evidence |
|---|---|---|
| 0–3 min | Explain the fictional support sponsor, workflow and acceptance criteria. Clarify what would have to change for a real customer. | Reasoned requirements, scope boundaries, measurable acceptance |
| 3–6 min | Run the [four-case check](../recruiter_check.py) or inspect a recorded result; explain what is actually executed and what is mocked. | Live outputs or a clear trace from test runner to case implementation, with synthetic/local scope |
| 6–9 min | Walk through the migration and ambiguous CRM write. Ask why blindly repeating a request is not safe. | Stable idempotency key, atomic receipt, operator reconciliation before retry; inspect [batch_intake.py](../batch_intake.py) and [crm_sync.py](../crm_sync.py) |
| 9–12 min | Explain the AI rollout HOLD and why higher aggregate accuracy is not sufficient. | Per-class risk, independently labeled customer data, human review, reversible shadow rollout; inspect [release_gate.py](../release_gate.py) |
| 12–15 min | Choose the first real-customer integration and design its pilot. Ask about auth, tenant boundaries, observability, rollback, and success measurement. | Prioritized next steps and honest boundaries, not claims of production experience |

### Interview scorecard

Rate each of the five dimensions from 0 (not demonstrated) to 2 (explains and demonstrates independently). A proposed follow-up threshold is 7/10, with no zero in debugging or deployment judgment; use your own hiring criteria.

| Dimension | What earns 2 |
|---|---|
| Customer discovery | Converts an ambiguous workflow into testable acceptance criteria |
| System implementation | Explains actual code and data flow; can modify or run it |
| Debugging and integration | Reproduces failure, preserves data, demonstrates a safe recovery |
| AI and deployment judgment | Separates model accuracy from operational risk and shows a release decision |
| Communication and ownership | Clearly states contributions, AI assistance, assumptions, and limitations |

## Optional 30-minute technical working session

Use the [customer SLA change lab](interview-lab.md) for a deeper evaluation: run the deterministic six-case rehearsal, implement a small read-only warning policy, run the disclosed acceptance checker and discuss rollout. This assesses a candidate's own code and communication; the optional extension has not been pre-solved or performed by Sushant. The baseline rehearsal itself is fully implemented and tested.

## Practical evaluation command

```sh
git clone https://github.com/401kAlternate/fde.git
cd fde
python -m pip install -r requirements-api.txt
python recruiter_check.py
```

Use a Python 3.12 virtual environment. The exercises use temporary synthetic databases and local/mock receivers. No API keys or paid services are required. Read the [committed evidence snapshot](recruiter-evidence.md) if local setup is inconvenient; it is not a live test.

## What is not established

No paid customer rollout, independently assessed candidate interview performance, measured customer ROI, production multi-tenant security, or comprehensive hosted security/load validation is claimed. The next meaningful test is a hiring team's live working session or an approved real-customer pilot. Sushant's portfolio was developed with AI assistance; ask him to explain what he contributed, what he learned, and what he can change without assistance.

For hiring discussions or to request a live walkthrough, [email Sushant](mailto:sushantgandhi18k@gmail.com).
