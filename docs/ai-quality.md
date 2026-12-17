# AI quality and decision provenance — 17 December 2026

## Measurement contract
The 60-example fixture in fixtures/synthetic_holdout_v1.csv contains 20 synthetic tickets per category (billing, technical, general). It includes keyword-positive, implicit-intent, and mixed-keyword cases. Labels reflect the intended primary support need; ambiguous labels require expert adjudication in a real pilot. The fixture and SHA-256 were frozen before evaluating the unchanged classifier. There was no tuning on this fixture. It is an internally authored challenge set, not independent, representative, or customer-derived. The original 10-example fixture remains unchanged.

Run `python evaluation_lab.py` for the full reproducible JSON report. It validates the fixture checksum and reports support, precision, recall, F1, macro F1, confusion matrix, misclassified example IDs and a proposed quality gate. Precision is zero when no predictions exist for a category. The optional `--require-pass` flag exits 2 when the gate is not met. CI reports the gate and tests the evaluator; CI deliberately does not pretend that a passing software test certifies classifier quality.

## Measured deterministic rule results
| Category | Correct / support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Billing | 11 / 20 | 84.6% | 55% | 0.667 |
| Technical | 10 / 20 | 100% | 50% | 0.667 |
| General | 19 / 20 | 51.4% | 95% | 0.667 |

Overall 40/60 = 66.7%; macro F1 = 0.667. The prior 9/10 result used a different small fixture, not a comparable performance trend. Proposed release targets (not industry standards): ≥95% accuracy and ≥90% recall in every category. **NO-GO for autonomous or customer rollout.** 18 examples with billing/technical intent fall through to general; two mixed-keyword examples route to billing. No real model accuracy has been measured.

## Operator workflow
In Review queue, a signed-in operator may request a configured model's suggestion with explicit transmission consent. Every completed suggestion records case ID, suggested category, source (AI or rules fallback), configured model identifier, provider attempts, elapsed time and timestamp. The record survives an app restart. No raw response, API key or ticket text is copied into the provenance table. The original case still stores the message in plaintext; no customer data in this demo.

The operator explicitly selects the suggestion considered and chooses the final category. Approval, assignment, review-decision row and lifecycle event share one transaction. A suggestion from a different case cannot be linked. API or manual reviews may remain unlinked; they still record the initial rule prediction and chosen category. A late suggestion completed after approval is retained but not retroactively linked. Historical reviews before this release are not backfilled. A process crash before persistence can lose a completed provider response; this is not immutable audit or exactly-once inference.

AI quality workspace presents the synthetic quality report plus persisted suggestions, reviews, fallback counts and human agreement. Agreement is NOT ground-truth accuracy, and unlinked or fallback reviews are excluded from AI agreement.

## Next acceptance gate
Create a consented, independently labeled representative holdout with customer SMEs, a separately versioned development set, clear label rules and disagreement adjudication. Compare rules and a configured LLM on the representative data, including abstention, cost and latency. Keep human routing overrides and report confidence intervals, per-class support and subgroup failure modes. Treat this now-public synthetic fixture as a regression/challenge set, not a future blind test. No live provider or Render validation in this milestone.
