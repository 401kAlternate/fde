# Forward Deployed Engineering | Portfolio brief

## Support Operations Lab
Built an offline-first support routing prototype with Python, SQLite, FastAPI, Streamlit and Docker. Implemented validated ingestion, idempotency, human approval, optional LLM suggestions, bounded retries, deterministic fallback and authenticated API endpoints.

## Verified evidence
Main branch baseline commit `9f62d32d2d1f6fc578887555d41525f28ce7753c` passed [GitHub Actions](https://github.com/401kAlternate/fde/actions/runs/48475213837), including automated tests, Docker build and container runtime smoke test. The deterministic classifier correctly labels 9 of 10 synthetic evaluation examples. This is not a production accuracy estimate.

## Five-minute interview demo
1. Import sample tickets and repeat import to demonstrate idempotency.
2. Show review queue and record a human decision.
3. Run benchmark and discuss the missed example.
4. Demonstrate mocked provider failure and fallback.
5. Explain authenticated API, deployment verification and the startup-race fix.

## Scope and next steps
Synthetic portfolio project, not a paid customer engagement. Live LLM performance, production security, external CRM connectivity and measured customer ROI remain unverified. For a customer pilot, establish baseline review time and acceptance criteria, then evaluate authorized representative data before rollout.
