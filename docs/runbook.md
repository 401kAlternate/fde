# Runbook

Python 3.10+, no dependencies. From repository root:

```sh
python app.py ingest sample.csv
python app.py queue
python app.py review 1 billing
python app.py metrics
python app.py evaluate evaluation.csv
python -m unittest discover -s tests -v
```

Local demo only; never ingest sensitive records. SQLite stores messages in plaintext. Back up the database before changes. The classifier is rule-based, not an LLM. The evaluation is synthetic. No real customer deployment or ROI is claimed.
