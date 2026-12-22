# Relay — Forward Deployed Engineering (FDE) Portfolio

[![CI](https://github.com/401kAlternate/fde/actions/workflows/ci.yml/badge.svg)](https://github.com/401kAlternate/fde/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**An end-to-end, runnable customer support operations pilot built to demonstrate Forward Deployed Engineering.**

Relay turns a fictional customer's support process into a working application: intake, AI-assisted triage, human review, assignment, escalation, resolution, notification delivery, CRM reconciliation and business-impact measurement. Built as an AI-assisted independent portfolio by **Sushant Gandhi**.

> **Scope:** Synthetic customer engagement; local single-organization demonstration. No production customer deployment or realized ROI is claimed.

## Hiring: Sushant Gandhi

**Target roles:** Associate / Junior Forward Deployed Engineer, Applied AI Engineer, AI Solutions Engineer (India or remote from India; open to relocation across India).

MCA graduate with a customer-operations and marketing automation background, transitioning into FDE through AI-assisted engineering. Relay demonstrates how a customer requirement becomes an implementation, an acceptance test, a deployment decision and a handover.

**Recruiters:** [Email Sushant](mailto:sushantgandhi18k@gmail.com) · [GitHub profile](https://github.com/401kAlternate) · [One-page hiring review](docs/hiring-review.md) · [Open the live recruiter sandbox](https://fde-ctox.onrender.com/)

| Your time | Best next step |
|---|---|
| 60 seconds | [Read the recorded four-case evidence](docs/recruiter-evidence.md) — no install, account, or live demo required |
| 5 minutes | [Open the live recruiter sandbox](https://fde-ctox.onrender.com/) — try the working support pilot; [recruiter brief](docs/recruiter-brief.md) |
| 15 minutes | [Use the hands-on interview rubric](docs/hiring-review.md#15-minute-working-session) — practical assessment, not a résumé checklist |
| Engineering review | [Run all four cases](#reproduce-all-four-customer-cases) · [123-test CI, December 22](https://github.com/401kAlternate/fde/actions/runs/51013936786) · [Architecture](#architecture) |

**Technical interview:** [Live coding and customer change lab](docs/interview-lab.md). Run a 24-hour to 8-hour SLA rehearsal using the real lifecycle and escalation code; the optional candidate-authored extension has an executable acceptance checker.

## Four customer scenarios, four verified engineering deliverables

**4/4 case exercises passed on December 22, 2026.** The AI quality gate itself failed, so production promotion remains blocked. [Inspect the actual rerun](docs/recruiter-evidence.md).

| Customer problem | FDE deliverable | Verified synthetic/local evidence |
|---|---|---|
| 001: Support operations | [AI-assisted support pilot](docs/case-001-customer-deployment.md) | Intake, human routing, resolution, audit and integration acceptance |
| 002: Enterprise migration | [Retry-safe backlog cutover](docs/case-002-backlog-migration.md) | 1,000 rows, 900 unique cases, 18 deliberately discarded receipts recovered |
| 003: Integration incident | [CRM outage recovery](docs/case-003-crm-recovery.md) | 100 matching records, 40 blind retries blocked, zero duplicates |
| 004: AI deployment decision | [Quality gate, human-review prioritization and rollback](docs/case-004-ai-release-decision.md) | 105 examples, 41 corrected errors and 6 new errors; 8/11 candidate errors prioritized vs 4/11 FIFO at 31 slots; HOLD shadow only |

All case study customers and datasets are synthetic. Production readiness is distinct from implementation and test completion. Read the decisions and reproducible evidence, not simply the features.

## Reproduce all four customer cases

For a terminal-only assessment (no Streamlit, Docker, API key, or cloud account required):

```sh
git clone https://github.com/401kAlternate/fde.git
cd fde
python -m pip install -r requirements-api.txt
python recruiter_check.py
```

The single command executes the support acceptance flow, 1,000-row migration, 100-case CRM fault drill, and paired AI release decision. It exits nonzero for an engineering failure; a justified AI HOLD is reported separately. Use `--format json` for machine-readable results. [Latest recorded execution](docs/recruiter-evidence.md) · [Runner source](recruiter_check.py) · [Runner tests](tests/test_recruiter_check.py).

## Interactive application walkthrough

**Hosted recruiter sandbox:** [Open the live recruiter sandbox](https://fde-ctox.onrender.com/) (no login or installation). Render may take a minute to wake up. On December 22, 2026 the public marker, 12-workspace navigation and isolated acceptance demo were verified at displayed commit `1c119f77b7db`; a follow-up at `fde93afed533` manually verified intake, human approval, resolution, mock notification and CRM receipts, audit and two-tab session reset isolation. See [scope and five-minute walkthrough](docs/hosted-demo.md). No real customer data, live providers or credentials. The other three cases are reproducible using the terminal runner.

**Option A — Docker Compose** (Docker Desktop or Docker Engine with Compose v2):

```sh
git clone https://github.com/401kAlternate/fde.git
cd fde
docker compose up --build
```

- **[Open Relay at localhost:8501](http://localhost:8501)** (after startup)
- [Interactive REST API at localhost:8000/docs](http://localhost:8000/docs)
- Default local demo API token: `relay-local-demo-only` (loopback only; never deploy publicly).

**Option B — Python 3.12:**

```sh
git clone https://github.com/401kAlternate/fde.git
cd fde
python -m venv .venv
# Activate: source .venv/bin/activate (macOS/Linux)
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r requirements-api.txt
python -m streamlit run dashboard.py --server.address 127.0.0.1
```

No API keys or paid accounts required for the local demo. On Overview, select **Load three sample tickets** to practice the workflow, or **Run isolated acceptance demo** to execute the scripted journey in an independent temporary database. For Windows setup, API testing, persistence and troubleshooting, see the [complete getting-started guide](docs/getting-started.md).

## What makes this an FDE project?

Forward deployed engineering connects customer discovery, implementation, testing, field deployment decisions and measurable business outcomes. In this case, the customer is simulated, and the engineering tests are real.

| FDE responsibility | Implementation and evidence |
|---|---|
| Discovery and requirements | [Customer case](docs/case-001-customer-deployment.md), [discovery playbook](docs/customer-discovery-playbook.md), fictional sponsor, workflow and acceptance criteria |
| Solution engineering | Twelve interactive Streamlit workspaces, FastAPI v2, SQLite/WAL, versioned schema and human approval |
| Customer-system integration | [Retry-safe API intake](docs/intake-retries.md), transactional outbox, CRM adapter and [reconciliation](docs/reliability.md) |
| Applied AI and quality | Deterministic baseline, optional consent-gated live LLM, offline shadow candidate, [frozen evaluation](docs/ai-quality.md) and persisted review provenance |
| Deployment and reliability | Docker, Compose, scoped API tokens, GitHub Actions, [background worker](docs/background-worker.md), [capacity benchmark](docs/capacity-benchmark.md) |
| Acceptance and business impact | [Pilot protocol](docs/pilot-protocol.md), SLA and assumption-based impact model, [GO/NO-GO](#production-readiness-and-limitations) |

## Architecture

```mermaid
flowchart LR
  C[Customer or integration] --> UI[Streamlit: 12 workspaces]
  C --> API[FastAPI v2: scoped REST]
  UI --> L[Shared lifecycle service]
  API --> L
  L --> DB[(SQLite pilot database)]
  L --> R[Rule suggestion]
  DB --> W[Optional local shadow worker]
  W --> DB
  DB --> H[Human review and assignment]
  H --> O[Resolution and outbox]
  O --> N[Notification adapter]
  O --> CRM[CRM adapter]
  DB --> A[Audit, SLA, evaluation and impact]
  N -. injected mock in demo .-> E[External receiver]
  CRM -. injected mock in demo .-> E
```

UI and API share a database file when running on the same host (Compose configures this). Separate hosting services cannot safely share SQLite by default. The legacy v1 API represents an earlier toy queue; v2 is the customer lifecycle.

## Reproducible demonstration

```sh
python demo_scenario.py
python -m unittest discover -s tests -v
```

The first command needs only Python's standard library. It runs three synthetic tickets through nine acceptance checks including repeat-safe intake, worker inference, SLA escalation on a simulated clock, scripted human decisions, ambiguous notification receipt recovery, mock CRM synchronization and persisted audit state. No external API calls.

### Recorded engineering evidence

| Evidence | Recorded result | Scope |
|---|---|---|
| [123-test CI, December 22](https://github.com/401kAlternate/fde/actions/runs/51013936786) | 123 automated tests passed; 4/4 case exercises; six SLA interview rehearsal checks; full-stack Compose smoke | GitHub Actions on PR #20 head `92c432f`, December 22; merged to main. Not production acceptance. |
| [116-test CI, December 22](https://github.com/401kAlternate/fde/actions/runs/51006509144) | 116 automated tests passed; 4/4 recruiter exercises; container and full-stack Compose smoke succeeded | GitHub Actions on PR #19 head `edae8f5`, December 22; code merged to main. Not production or customer acceptance. |
| [CI, Project 004 release](https://github.com/401kAlternate/fde/actions/runs/50790677644) | 110 automated tests passed; isolated acceptance, worker and concurrent HTTP checks, container smoke and full-stack Compose smoke succeeded | GitHub Actions on main commit `232a939`, December 21, 2026; not public-host or customer acceptance |
| [Retry intake](docs/intake-retries.md) | 12 concurrent requests, one persisted case and background job | Local integration test |
| [Concurrent API benchmark](docs/capacity-benchmark.md) | 10,000 lifecycles, 30,000 HTTP requests, 20 clients, p95 90.8 ms, zero failed requests or lost acknowledged cases | Loopback HTTP and local storage; not live hosting |
| [Worker benchmark](docs/background-worker.md) | 1,000 jobs, four local processes, 0.970 s, no dead jobs | Same-host synthetic workload |
| [Frozen AI challenge](docs/shadow-classifier.md) | Shadow candidate 38/45 (84.4%) vs incumbent 19/45 (42.2%) | Synthetic only; proposed 95% quality gate not met |

Run the evaluation and benchmarks locally:

```sh
python evaluation_lab.py
python shadow_evaluation.py
python concurrent_benchmark.py --cases 1000 --clients 20 --require-pass
python worker_benchmark.py --cases 1000 --workers 4
```

## Repository guide

- **[FDE Project 003 — CRM integration outage recovery](docs/case-003-crm-recovery.md):** durable attempt ledger, operator reconciliation, bounded retries and 100-case real loopback HTTP fault drill.
- **[FDE Project 002 — Retry-safe backlog migration](docs/case-002-backlog-migration.md):** deployable local CSV import, dry-run validation, scoped API, reconciliation and 1,000-record synthetic cutover evidence.
- **[Relay FDE Wiki](docs/wiki/Home.md):** 17 linked pages for users, engineers, contributors and hiring teams. [Native Wiki publishing instructions](docs/wiki-publishing.md).
- **Recruiters:** [Hiring review](docs/hiring-review.md), [actual execution snapshot](docs/recruiter-evidence.md), [five-minute recruiter brief](docs/recruiter-brief.md) and [interview demonstration](docs/interview-release.md).
- **Operators:** [Getting started](docs/getting-started.md), [hosted sandbox](docs/hosted-demo.md) and [runbook](docs/runbook.md).
- **Engineers:** `customer_app.py` (UI), `api.py` (REST), `lifecycle.py` (workflow), `storage.py` (migrations), `job_queue.py` / `shadow_worker.py` (durable shadow inference), `delivery.py` / `crm_sync.py` (integration adapters), `fixtures/` (synthetic labeled data), `tests/` (regressions).
- **Reviewers:** [Scaling roadmap](docs/scaling-roadmap.md), [quality decisions](docs/shadow-classifier.md), [production boundary](#production-readiness-and-limitations).
- **Contributors:** [Contribution guide](CONTRIBUTING.md), [security policy](SECURITY.md), [MIT license](LICENSE).

## Production readiness and limitations

**GO:** local synthetic demo and controlled portfolio review; public sandbox with a verified one-ticket browser walkthrough and two-tab isolation check. **NO-GO:** production customer rollout.

Representative, independently labeled data, actual customer discovery/sign-off and measured adoption/ROI are outstanding. Comprehensive hosted load, security and failure-mode validation, live external integration verification, individual identity and tenant isolation, PostgreSQL/multi-host durability, backup/restore tests and production monitoring remain gaps. The API supports scoped tokens; the optional browser password is a shared gate, not individual identity. No external messages or live LLM calls occur in the default demo. For authorized staging experiments, set secrets in the environment and use trusted HTTPS endpoints, synthetic data and explicit operator consent; read the [runbook](docs/runbook.md) first.

The earlier serial test resolved 100 local cases in 0.363 seconds (p95 5.44 ms); no customer handling or network time was included. Scenario economics are not measured savings. Human approval remains required because the model's release gate is not met.

## License and authorship

[MIT License](LICENSE), copyright Sushant Gandhi. AI-assisted development, workflow design, requirements, testing, architecture and deployment troubleshooting. No claim of unaided authorship or real customer outcomes.
