# Relay | Forward Deployed Engineering Portfolio

[![CI](https://github.com/401kAlternate/fde/actions/workflows/ci.yml/badge.svg)](https://github.com/401kAlternate/fde/actions/workflows/ci.yml)

**Customer problem:** Support teams need accountable ticket routing, timely resolution and evidence of operational impact.

Relay is a synthetic customer pilot demonstrating discovery-to-delivery engineering, not a production SaaS product.

## Start here

- [15-minute interview demonstration](docs/interview-demo.md)
- [Customer case study](docs/case-study.md)
- [Pilot measurement protocol](docs/pilot-protocol.md)
- [Operational runbook](docs/runbook.md)
- [Recruiter brief](docs/recruiter-brief.md)

## Application journey

Configure pilot → Submit request → Classify → Human approval → Assign operator → Resolve → Queue notification → Measure SLA and economics.

The Streamlit workspace includes eight screens, persistent SQLite configuration and case ownership, optional shared-password access, consent-gated AI suggestions with rule fallback, and measured SLA metrics. External notification delivery and individual identity management are not implemented.

## Architecture

Browser → Streamlit dashboard.py → customer_app.py → lifecycle.py → SQLite.
Optional AI: reliability.py → ai_classifier.py → configured model provider.
The legacy CLI and REST API demonstrate separate ticket storage; they are not yet unified with the browser lifecycle.

## Evidence

[Passing assignment release CI](https://github.com/401kAlternate/fde/actions/runs/49495267038). Check the latest workflow for the revision being demonstrated. Live Render acceptance and real customer outcomes are not independently verified.

## Quick start

Python 3.10+.

```sh
python app.py ingest sample.csv
python app.py queue
python app.py review 1 billing
python app.py metrics
python app.py evaluate evaluation.csv
python -m unittest discover -s tests -v
```

## Browser demo

```sh
python -m pip install -r requirements.txt
python -m streamlit run dashboard.py --server.address 127.0.0.1
```

Optional AI: set OPENAI_API_KEY and OPENAI_MODEL to an available chat-completions model supporting JSON mode. Never commit credentials. The AI suggestion is opt-in and does not change the stored rule prediction or human decision. API calls may incur charges. Do not send sensitive data.

## Evidence and limitations

See docs/case-study.md and docs/runbook.md. Rule evaluation uses ten synthetic examples, not representative customer data. AI tests mock network responses; live provider accuracy and browser deployment are unverified. Optional shared-password UI gate; no individual identity or production CRM integration. Synthetic demo only.

## REST API and Docker

```sh
python -m pip install -r requirements-api.txt
export FDE_API_TOKEN=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs for interactive API documentation. Use the bearer token for protected endpoints. Docker: `docker build -t fde-api .` then `docker run --rm -p 127.0.0.1:8000:8000 -e FDE_API_TOKEN -v fde-data:/data fde-api`. The CRM adapter exports reviewed categories to a new local JSON file only. No live CRM connection. The API uses a shared token, not enterprise identity; do not expose it publicly without TLS and additional security controls.

## Evaluation and economics

```sh
python benchmark.py
python economics.py --volume 3600 --baseline-seconds 60 --review-seconds 30 --hourly-cost 100 --monthly-api-cost 500
```

Optional paid AI comparison: `python benchmark.py --ai --allow-external` with configured credentials and synthetic data only. Reports include confusion matrix, accuracy, failures and latency. Economics inputs are hypothetical and in a consistent user-selected currency. See docs/pilot-protocol.md. No measured customer ROI or live model performance is claimed.
