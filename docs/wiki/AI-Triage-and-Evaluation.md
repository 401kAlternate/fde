# AI triage and evaluation

[Home](Home.md) · [Repository](https://github.com/401kAlternate/fde)

## Three decision paths

- **Incumbent:** deterministic billing/technical/general rules.
- **Shadow:** TF-IDF word/character trigram centroid candidate trained on 90 synthetic development examples. Similarity and margin are not probability or confidence calibration.
- **Optional live suggestion:** configured external model only after signed-in operator consent; bounded retry and deterministic fallback. The default demo has no external requests.

The final category and assignment are selected by a human. Persisted suggestion metadata and review linkage support analysis, but agreement with the operator is not independent ground-truth accuracy.

| Synthetic set | Rules | Shadow |
|---|---:|---:|
| 60-example regression | 40/60 (66.7%) | 56/60 (93.3%) |
| 45-example challenge | 19/45 (42.2%) | 38/45 (84.4%) |

Challenge recall: billing 80%, technical 93.3%, general 80%. The proposed gate is ≥95% accuracy and ≥90% recall every class; **NO-GO** for promotion. Same-author synthetic sets are neither independent nor representative.

```sh
python evaluation_lab.py
python shadow_evaluation.py
```

Next: consented, independently adjudicated representative holdout, frozen labels, no test training, measure fallback, latency, provider cost and per-class errors. See [quality documentation](https://github.com/401kAlternate/fde/blob/main/docs/ai-quality.md) and [shadow evidence](https://github.com/401kAlternate/fde/blob/main/docs/shadow-classifier.md).

