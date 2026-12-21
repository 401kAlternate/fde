# FDE interview walkthrough

[Home](Home.md) · [Repository](https://github.com/401kAlternate/fde)

## Five-minute recruiter path

1. **0–1 min:** Explain fictional support director's pain and why Relay selects human-controlled triage.
2. **1–2 min:** Load three samples, repeat intake, show no duplicate case.
3. **2–3 min:** Compare rule/shadow, approve, assign and resolve.
4. **3–4 min:** Show audit, mock notification receipt, CRM external ID and SLA.
5. **4–5 min:** Show evidence: 10,000 local cases benchmark, nine acceptance checks, failed AI quality gate and next pilot plan.

## Technical defense

- Why SQLite? Low-friction single-host proof; PostgreSQL and tenant isolation next.
- Why human review? Synthetic challenge misses the proposed quality threshold.
- Why outbox? Resolution and event creation atomic; external delivery remains a separate uncertain operation.
- Why fencing? An expired worker cannot overwrite the replacement's prediction.
- What did the customer gain? A demonstrated workflow and hypothetical capacity value only, no actual customer deployment or realized ROI.

Sushant Gandhi's positioning: marketing operations professional transitioning to FDE through an independent AI-assisted portfolio. Explain requirements, decisions, tests and deployment debugging accurately; do not imply unaided authorship. Read [recruiter brief](https://github.com/401kAlternate/fde/blob/main/docs/recruiter-brief.md), [interview demo](https://github.com/401kAlternate/fde/blob/main/docs/interview-release.md) and [capability evidence](https://github.com/401kAlternate/fde/blob/main/docs/capability-evidence.csv).

