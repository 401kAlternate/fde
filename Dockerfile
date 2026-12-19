FROM python:3.12-slim
WORKDIR /app
COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt && useradd --create-home appuser && mkdir /data && chown appuser /data
COPY api.py lifecycle.py storage.py job_queue.py shadow_worker.py candidate_classifier.py triage.py app.py crm_adapter.py sample.csv evaluation.csv ./
COPY fixtures/development_v2.csv fixtures/development_v2.sha256 ./fixtures/
USER appuser
ENV FDE_DB=/data/tickets.sqlite
EXPOSE 8000
CMD ["uvicorn","api:app","--host","0.0.0.0","--port","8000"]
