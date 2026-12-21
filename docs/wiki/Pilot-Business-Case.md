# Pilot business case and acceptance

[Home](Home.md) · [Repository](https://github.com/401kAlternate/fde)

## Hypothesis (not realized ROI)

| Input | Fictional assumption |
|---|---:|
| Monthly tickets | 10,000 |
| Current / target triage | 5 min / 2 min |
| Cost per hour | INR 500 |
| Monthly incremental cost | INR 25,000 |

Potential released capacity: (10,000 × 3)/60 = 500 hours/month. Gross scenario value INR 250,000; net modeled value INR 225,000/month. This is capacity arithmetic, not measured savings or revenue. Adjust volume, adoption, time saved and cost in Impact lab.

## Real field experiment

1. Obtain consent from an actual sponsor; record security restrictions.
2. Measure representative baseline manual handling time and routing quality.
3. Freeze independent holdout labels and acceptance gates.
4. Compare assisted workflow on comparable cases; measure review time, errors, latency, fallback and actual charges.
5. Verify staging CRM, notification idempotency, rollback and operational handover.
6. Obtain explicit sponsor acceptance; otherwise stop/revise.

Record sample sizes, exclusions, model versions, date and uncertainty. Current synthetic acceptance is GO; production is NO-GO. See [pilot protocol](https://github.com/401kAlternate/fde/blob/main/docs/pilot-protocol.md), [economics source](https://github.com/401kAlternate/fde/blob/main/economics.py) and [case study](https://github.com/401kAlternate/fde/blob/main/docs/case-001-customer-deployment.md).

