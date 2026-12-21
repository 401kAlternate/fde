# Getting started

[Home](Home.md) · [Repository](https://github.com/401kAlternate/fde)

## Local launch (no paid provider required)

Install Git and Docker with Compose v2, or Python 3.12. From a fresh terminal:

```sh
git clone https://github.com/401kAlternate/fde.git
cd fde
docker compose up --build
```

Open http://localhost:8501 for the workspace and http://localhost:8000/docs for Swagger. The example API bearer token is `relay-local-demo-only`, strictly for this loopback-only demo. The services share a named SQLite volume; stopping containers does not erase it.

Alternatively:

```sh
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r requirements-api.txt
python -m streamlit run dashboard.py --server.address 127.0.0.1
```

From Overview, load three sample tickets and open Review queue. The isolated acceptance demo executes nine scripted checks without modifying the interactive database.

**Verify:** launch the UI, load samples twice (no duplicates), approve one, resolve it, inspect the audit and outbox. Avoid real customer data. See [full setup guide](https://github.com/401kAlternate/fde/blob/main/docs/getting-started.md) and [Operator workflow](Operator-Workflow.md).

