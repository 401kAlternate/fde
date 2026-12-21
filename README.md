# Relay — Forward Deployed Engineering case portfolio

[![CI](https://github.com/401kAlternate/fde/actions/workflows/ci.yml/badge.svg)](https://github.com/401kAlternate/fde/actions/workflows/ci.yml)

**Customer problem:** Reduce support triage workload while preserving human oversight, security and operational reliability.

This is an AI-assisted engineering portfolio and synthetic customer engagement, not a deployed production customer product.

## Start here
- [Recruiter brief: 5-minute tour and verified evidence](docs/recruiter-brief.md)
- [Retry-safe CRM intake: integration contract and tests](docs/intake-retries.md)
- [Case 001: customer deployment and acceptance decision](docs/case-001-customer-deployment.md)
- [Interview demonstration and technical defense](docs/interview-release.md)
- [Pilot measurement protocol](docs/pilot-protocol.md)
- [Operational runbook](docs/runbook.md)
- [Notification failure recovery and reconciliation](docs/reliability.md)
- [AI quality evaluation and human-review provenance](docs/ai-quality.md)
- [Shadow classifier: measured comparison and deployment decision](docs/shadow-classifier.md)
- [Concurrent capacity benchmark and database migration](docs/capacity-benchmark.md)
- [Durable background worker and recovery tests](docs/background-worker.md)

## Verified evidence
[CI run 50488671617](https://github.com/401kAlternate/fde/actions/runs/50488671617): 70 automated tests, container smoke, concurrent HTTP smoke and multi-process worker smoke. In a separate local 1,000-job benchmark, four independent worker processes drained all 1,000 synthetic jobs in 0.970 seconds with one persisted prediction per job and no dead jobs. Not a multi-host or live-provider benchmark.

[CI run 49529990930](https://github.com/401kAlternate/fde/actions/runs/49529990930): 29 tests passed, three-case synthetic acceptance journey and Docker API smoke passed. Serial local SQLite benchmark: 100 cases in 0.363 seconds, median 3.22 ms, p95 5.44 ms. Excludes network, AI and human handling. Original rule baseline 9/10 synthetic examples. On the new frozen 60-case synthetic challenge, the unchanged rules score 40/60 (66.7%), macro F1 0.667; the proposed quality gate is NOT MET. This is not a representative customer or live-model evaluation. The offline shadow candidate scores 56/60 (93.3%) on that regression and 38/45 (84.4%) on a new synthetic challenge, versus the incumbent's 19/45 (42.2%). Both candidate gates remain unmet; it is advisory only. The local 10,000-case/20-client capacity test completed 30,000 HTTP requests with p95 90.8 ms, zero failed requests and zero lost acknowledged cases. See the capacity report for exact scope and raw evidence.

## Workflow
Configure → Intake → Human review → Assign → Escalate if overdue → Resolve → Notification delivery → CRM reconciliation → Audit → Impact.

Twelve Streamlit workspaces, including AI quality. FastAPI v2 shares the lifecycle schema with the browser when configured to use the same database. Legacy v1 remains separate. SQLite is a single-organization pilot choice; separate cloud services do not automatically share storage.

## Run locally
Python 3.12 recommended.
```sh
python -m pip install -r requirements.txt -r requirements-api.txt
python -m unittest discover -s tests -v
python pilot_benchmark.py --cases 100
python evaluation_lab.py
python shadow_evaluation.py
python concurrent_benchmark.py --cases 1000 --clients 20 --require-pass
python worker_benchmark.py --cases 1000 --workers 4
python -m streamlit run dashboard.py --server.address 127.0.0.1
```

API: optional Idempotency-Key on POST /v2/cases returns the original 201 response for the same message; different message with the same key returns 409. Operator-scoped GET /v2/cases/{key}/shadow returns persisted candidate evidence. Set FDE_API_TOKEN securely and run python -m uvicorn api:app --host 127.0.0.1 --port 8000. Open /docs. Optional separate FDE_INTAKE_TOKEN, FDE_OPERATOR_TOKEN and FDE_REPORT_TOKEN provide scoped access. Docker: docker build -t fde-api . and docker run --rm -p 127.0.0.1:8000:8000 -e FDE_API_TOKEN -v fde-data:/data fde-api.

## Configuration
FDE_DB selects SQLite path. RELAY_SHADOW_ASYNC=1 optionally queues local shadow inference; run python shadow_worker.py with the same database file on the same host. Default is synchronous. RELAY_OPERATOR_PASSWORD enables shared browser access gate. OPENAI_API_KEY and OPENAI_MODEL enable consent-gated optional AI suggestions for signed-in operators. RELAY_WEBHOOK_URL and RELAY_CRM_URL select trusted HTTPS endpoints; RELAY_CRM_TOKEN is optional. Never commit secrets. Use synthetic data only. External delivery is manual; receiving systems must honor idempotency keys. Ambiguous and interrupted attempts block retries until operator-verified reconciliation; known-safe retries are bounded to three attempts. Live endpoints have not been verified.

## Acceptance decision
GO for controlled synthetic demonstration. NO-GO for production: representative evaluation, real customer pilot, live integration and Render verification, individual identity, tenant isolation and verification of recovery against a live receiver remain outstanding. Scenario economics are not measured savings.

## Candidate contribution
AI-assisted development, customer workflow design, requirements, testing, architecture and deployment troubleshooting. No claim of unaided authorship or real customer outcomes.
