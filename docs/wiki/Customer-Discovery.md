# Customer discovery and problem framing

[Home](Home.md) · [Repository](https://github.com/401kAlternate/fde)

## Case 001: Support operations (fictional customer)

The simulated support director manages 15 agents and an assumed 10,000 tickets/month. Existing manual triage is modeled as five minutes; the hypothesized target is two. No customer interview or production baseline was performed. A forward deployed engineer starts by asking whether this workflow, volume, and pain are actually representative.

| Discovery question | Evidence to collect | Design implication |
|---|---|---|
| Where do tickets originate? | CRM/channel mapping, event identifiers | Stable, scoped retry keys |
| What is misrouting costing? | Reassignment counts and handling times | Human review, per-class error analysis |
| Who can approve a decision? | Roles and escalation owner | Scoped API and manual approval |
| What data may leave the system? | Security and privacy review | Synthetic demo, consent-gated integrations |
| How will success be measured? | Baseline and signed pilot rubric | Paired handling-time and quality tests |

## Acceptance agreement

Demonstrate intake, approval, resolution, SLA scan and delivery receipt. Agree quality and latency thresholds **before** measuring representative data; stop if security, accuracy or customer approval fails. Separate integration contract from customer-specific fields. See [case 001](https://github.com/401kAlternate/fde/blob/main/docs/case-001-customer-deployment.md), [discovery playbook](https://github.com/401kAlternate/fde/blob/main/docs/customer-discovery-playbook.md) and [Pilot business case](Pilot-Business-Case.md).

