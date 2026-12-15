# Relay — FDE interview demonstration

## Customer scenario
A fictional commerce support team needs faster routing, accountable ownership and measurable resolution performance. All demonstration records are synthetic.

## 15-minute walkthrough
| Minute | Action | Evidence |
|---|---|---|
| 0–2 | Explain customer problem and constraints | docs/case-study.md, docs/pilot-protocol.md |
| 2–4 | Configure organization, owner, SLA and volume | Customer configuration |
| 4–6 | Submit a synthetic refund request | Customer intake |
| 6–8 | Review classification and assign operator | Review queue |
| 8–10 | Resolve request and inspect queued notification | Resolution desk, Notifications |
| 10–12 | Inspect actual case counts and SLA; change economic assumptions | Impact lab |
| 12–14 | Explain failure recovery and API boundary | reliability.py, api.py, CI |
| 14–15 | Explain remaining production risks and pilot plan | docs/runbook.md |

## Reproducible setup
Install requirements.txt and requirements-api.txt. Run python -m unittest discover -s tests -v. Launch python -m streamlit run dashboard.py. Use a fresh FDE_DB path for a clean demo. Configure RELAY_OPERATOR_PASSWORD for the optional shared operator gate. Use synthetic data only.

## Interview acceptance gates
- Configuration persists across reloads.
- Intake creates a pending case.
- Review assigns a category and owner.
- Resolution creates exactly one outbox record.
- SLA metrics reflect stored timestamps.
- Incorrect operator password blocks the workspace when configured.
- AI provider failure falls back to rules; live AI is optional and requires consent.
- Show CI results for the exact demonstrated commit.
- Verify deployed URL and revision separately before claiming cloud acceptance.

## Evidence boundary
The UI lifecycle and legacy API use different storage models. The outbox is not external delivery. Operator labels are not individual identities. Economic scenarios are not measured ROI. No real customer pilot or live AI performance is claimed. Do not present this as production-ready.

## Interview discussion
Explain why SQLite and Streamlit were chosen for a small pilot, how the data model would evolve for concurrent tenants, and how to measure routing quality, resolution time, escalation rate and cost per resolved ticket against a customer baseline.
