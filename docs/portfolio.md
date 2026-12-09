# FDE portfolio evidence

## Support Operations Lab

Problem: hypothetical support team needs faster routing while preserving human oversight. Delivered: Python CLI, SQLite, optional OpenAI suggestions, Streamlit UI, authenticated FastAPI endpoints, Docker build, local CRM export, evaluation and retry/fallback. Evidence: source code, automated tests and GitHub Actions history. The dataset is synthetic; no real customer impact or live deployment is claimed.

## Demonstration sequence

1. Import sample tickets twice and show idempotency.
2. Review a ticket and show metrics.
3. Run benchmark and explain the known misclassification.
4. Run recovery tests and explain bounded retries.
5. Start local API and demonstrate unauthorized request rejection.
6. Explain pilot acceptance criteria, security gaps and deployment trade-offs.

## Interview discussion

Why deterministic baseline? Reproducibility and offline availability. Why human review? Avoid unsafe automatic routing. Why SQLite? Small local pilot; migration needed for multi-tenant scale. Why mock provider? Reproducible failure testing without secrets. Next: authorized customer pilot, representative dataset, actual model costs, authentication and hosted deployment.
