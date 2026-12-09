# FDE Portfolio | Support Operations Lab

Customer-facing engineering demo: validated CSV ingestion, deterministic ticket routing, SQLite persistence, human review, audit history and optional AI classification. Synthetic data only.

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

See docs/case-study.md and docs/runbook.md. Rule evaluation uses ten synthetic examples, not representative customer data. AI tests mock network responses; live provider accuracy and browser deployment are unverified. No authentication or production CRM integration. Local demo only.
