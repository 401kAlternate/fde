# Support triage case study

Hypothetical customer: support operations manager. Goal: reduce manual routing time without increasing misroutes. Architecture: CSV validation -> deterministic classifier -> SQLite -> human review -> metrics. Acceptance: reject invalid batches, deduplicate imports, reject repeat reviews, measure reviewed accuracy. Synthetic evaluation is not customer impact. Pilot: obtain authorized anonymized tickets, compare routing accuracy and review time against current workflow. Production gaps: authentication, retention, monitoring, CRM integration and LLM evaluation.
