# FDE interview practice

## 90-second demonstration
Explain the support backlog hypothesis, configure a synthetic pilot, submit a ticket, approve and assign, resolve, show audit and integration receipts. Explain that real customer ROI is unmeasured.

## Technical questions
1. Why not automate all routing? Baseline accuracy is 9/10 synthetic examples; human review limits misrouting.
2. How would you deploy into a customer CRM? Discover API contract, authentication, data mapping and rate limits; test staging, use idempotency and reconcile ambiguous delivery.
3. What happens after a crash during delivery? Current in-progress receipt needs reconciliation; do not blindly retry.
4. How do you prove ROI? Freeze representative baseline, measure paired manual and assisted handling times and quality, calculate capacity value minus costs.
5. Why SQLite? Single-organization pilot simplicity; production concurrency and isolation require a different design.
6. What did you personally build? Describe actual contribution and AI-assisted development honestly.
7. What is your go/no-go? Controlled synthetic demo yes; production no until accuracy, security and live acceptance pass.

## Practical coding rehearsal

Start with [the live SLA-change lab](interview-lab.md) and run `python interview_lab.py`. Explain pre/post metrics, historical threshold preservation, and the difference between a what-if and a customer contract. Then take a local branch, implement the optional warning policy without assistance, and run `python interview_lab.py --check-warning` against your own change. The unmodified repository intentionally returns 2 for this optional assessment; its normal regression suite remains green. Ask a hiring manager to assess your independent contribution and handover.

## Evidence
29 tests and 100-case local benchmark: https://github.com/401kAlternate/fde/actions/runs/49529990930
Case report: case-001-customer-deployment.md
