# System architecture

[Home](Home.md) · [Repository](https://github.com/401kAlternate/fde)

## Component boundaries

```mermaid
flowchart LR
    C[Customer or connector] --> API[FastAPI v2]
    U[Operator] --> UI[Streamlit]
    API --> L[Lifecycle service]
    UI --> L
    L --> D[(SQLite local database)]
    L --> R[Rule prediction]
    D --> W[Optional shadow worker]
    W --> D
    D --> H[Human approval and resolution]
    H --> O[Transactional outbox]
    O --> N[Notification adapter]
    O --> CRM[CRM adapter]
    D --> A[Metrics and audit]
```

| Code | Responsibility |
|---|---|
| [customer_app.py](https://github.com/401kAlternate/fde/blob/main/customer_app.py), [dashboard.py](https://github.com/401kAlternate/fde/blob/main/dashboard.py) | Twelve Streamlit workspaces and entry point |
| [api.py](https://github.com/401kAlternate/fde/blob/main/api.py), [lifecycle.py](https://github.com/401kAlternate/fde/blob/main/lifecycle.py) | Scoped REST API and shared workflow |
| [storage.py](https://github.com/401kAlternate/fde/blob/main/storage.py), [job_queue.py](https://github.com/401kAlternate/fde/blob/main/job_queue.py) | SQLite schema v3 and durable jobs |
| [candidate_classifier.py](https://github.com/401kAlternate/fde/blob/main/candidate_classifier.py), [ai_classifier.py](https://github.com/401kAlternate/fde/blob/main/ai_classifier.py) | Offline candidate and optional bounded external model |
| [delivery.py](https://github.com/401kAlternate/fde/blob/main/delivery.py), [crm_sync.py](https://github.com/401kAlternate/fde/blob/main/crm_sync.py) | Notification reconciliation and CRM adapter |
| [public_demo.py](https://github.com/401kAlternate/fde/blob/main/public_demo.py) | Temporary public sandbox isolation |

## Invariants

A new case and its intake event commit together; if enabled, the shadow job is created in that same transaction. Approval/assignment is a single state transition; resolution and outbox creation are atomic. No AI suggestion auto-approves a case. Network writes are outside the database transaction. UI and API share storage only when configured on the same host. Native PostgreSQL, multi-tenant identity and distributed workers are future work.

See [API and retries](REST-API-and-Idempotency.md) and [Scaling roadmap](Scaling-Roadmap.md).

