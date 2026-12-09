# Support Triage Lab
Problem: manual routing of customer support tickets. Acceptance: validate CSV, prevent duplicates, classify with explanations, allow one human review per ticket, measure agreement with reviews. Architecture: CSV → deterministic classifier → SQLite → local HTTP dashboard → review and metrics.
Run: Python 3.10+; no dependencies.
```sh
python -m unittest discover -s tests -v
python app.py ingest sample.csv
python app.py evaluate evaluation.csv
python app.py serve
```
Open http://127.0.0.1:8765 and use the terminal token for review. Use synthetic data only. The evaluation fixture has ten examples, including one deliberately missed technical case; it is not representative of production accuracy. No customer pilot, LLM integration, public deployment or business savings have been verified. Next: held-out labeled dataset, model comparison, authentication, CRM sandbox, monitoring and pilot with consent.
