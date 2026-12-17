# Shadow classifier — experimental customer triage improvement

## Design and data separation
The incumbent's deterministic keyword rules remain unchanged. The candidate (`tfidf-centroid-v2.0`) learns TF-IDF-weighted word and character trigram class centroids from 90 synthetic development examples (30 per category). It scores cosine similarity and flags low-evidence or close-margin results for attention. These similarities are not probabilities. All cases still require human approval, including those with a large margin.

The development data were authored separately and hashed before implementing and running the candidate. Candidate code was fixed before creating and evaluating the new 45-example challenge (15 per category). No candidate tuning was performed after observing either challenge's results. The older 60-case challenge was already public and its baseline known; it is a regression set. Exact normalized text overlap with development is checked. Since the same AI-assisted author designed both new fixtures, the data are synthetic and not independent, representative or blind. No live LLM inference or customer data were used.

- Development SHA-256: e896e365ea096d4673151085c811bd9ea0a2261469defc401113e2381efe8510
- The candidate uses only the versioned development fixture at runtime. The two evaluation files are never loaded by its training code.
- Run `python shadow_evaluation.py` to reproduce both comparisons (including confusion matrices, per-class metrics, error IDs and attention counts).

## Results
| Dataset | Examples | Incumbent | Candidate | Accuracy change | Candidate macro F1 |
|---|---:|---:|---:|---:|---:|
| Regression v1 | 60 | 40/60 (66.7%) | 56/60 (93.3%) | +26.7 pp | 0.933 |
| New synthetic challenge v2 | 45 | 19/45 (42.2%) | 38/45 (84.4%) | +42.2 pp | 0.844 |

Candidate recall on v2: billing 12/15 (80%), technical 14/15 (93.3%), general 12/15 (80%). 12/45 close-margin suggestions require attention. The release gate (95% accuracy and 90% recall per category) fails on both sets. It is a provisional target, not an industry standard. No autonomous rollout, no production readiness claim.

## Runtime integration
New lifecycle intake computes the candidate locally and persists model version, category, similarity margin, attention state and timestamp in the same transaction as the case and intake event. If the candidate fails, the incumbent persists normally and the shadow record is marked unavailable; no secret or failure contents enter the record. Existing rows are not backfilled. The stored incumbent prediction remains the default. The signed-in or demo operator can see the advisory candidate in Review queue and compare synthetic metrics and shadow-review agreement in AI quality. This agreement is not independent ground truth. Operator-scoped GET /v2/cases/{key}/shadow exposes the same evidence; intake and report tokens are denied. The API container includes the versioned development fixture.

## Promotion criteria
Obtain consented, independently adjudicated customer labels, fit on separate development data, validate on an untouched representative evaluation, compare with a configured live model, and measure review latency, costs, fallback and subgroup errors. Never train on the evaluation set used to report performance. Keep shadow mode until the agreed gate passes and customer approval is recorded.
