# Start using Relay

Relay is an independent, AI-assisted Forward Deployed Engineering portfolio by Sushant Gandhi. It is a local single-organization support operations pilot, not a production support product. You do not need an OpenAI key, a CRM account or a paid service.

## 1. Launch it

### Docker Desktop or Docker Engine with Compose v2

From a terminal in the repository:

```sh
git clone https://github.com/401kAlternate/fde.git
cd fde
docker compose up --build
```

Open [the workspace](http://localhost:8501) or [interactive API docs](http://localhost:8000/docs). The containers bind to the host's loopback interfaces and share a named SQLite volume. The default API token is **relay-local-demo-only** (development only; never reuse in a hosted environment). Do not expose these ports publicly. A user who can access the local browser can modify the synthetic database.

For interactive API testing, use the Swagger Authorize control, enter the token above, and call POST /v2/cases. Use an opaque `Idempotency-Key` such as `demo-integration:123`. A successful response returns a case ID. Open the browser workspace and find the new case in Review queue. See [intake retries](intake-retries.md) for the integration contract.

Use Ctrl+C to stop the attached session, or `docker compose down` to stop and remove the containers. **Data persists** in the named volume on ordinary stops/restarts. To deliberately erase *only this disposable Compose demo's data*, first confirm you no longer need it, then run `docker compose down -v` (destructive).

### Python option (Windows, macOS, Linux)

Install Python 3.12 and Git, clone the repository and enter the directory.

```sh
python -m venv .venv
```

Activate the environment:

- macOS/Linux: `source .venv/bin/activate`
- Windows PowerShell: `.\.venv\Scripts\Activate.ps1`
- Windows Command Prompt: `.venv\Scripts\activate.bat`

If activation is restricted, use the virtual environment's Python directly (Windows `.venv\Scripts\python.exe`; macOS/Linux `.venv/bin/python`) in place of `python`.

```sh
python -m pip install -r requirements.txt -r requirements-api.txt
python -m streamlit run dashboard.py --server.address 127.0.0.1
```

Open [localhost:8501](http://localhost:8501). The default SQLite file is `tickets.sqlite` in the working directory. Keep the terminal open. To launch the optional API in a separate terminal, use the same directory and virtual environment. Set a unique local API token:

```sh
# macOS/Linux
export FDE_API_TOKEN="replace-with-a-local-random-token"
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```

```powershell
# Windows PowerShell
$env:FDE_API_TOKEN = "replace-with-a-local-random-token"
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```

Open [localhost:8000/docs](http://localhost:8000/docs) and authorize with your local token. Configure FDE_DB identically if the processes run from different directories. No need to start the API to use the Streamlit workspace.

## 2. Explore the customer journey (five minutes)

| Step | Workspace | What to do and observe |
|---|---|---|
| 1 | Customer configuration | Set a fictional organization, owner, 24-hour SLA and monthly volume. |
| 2 | Overview | Click **Load three sample tickets**. Repeat safely: no duplicate sample cases, no reset of prior reviews. |
| 3 | Review queue | Compare rules with the offline shadow suggestion. Choose the actual category and assign an operator. |
| 4 | Resolution desk | Enter a fictional resolution and resolve each routed case. Outbox records are created atomically. |
| 5 | Audit trail | Inspect intake, approval and resolution events. |
| 6 | Notifications / CRM integration | Inspect the outbox, receipts and sync status. Live sends require explicit trusted endpoint configuration and operator authentication. |
| 7 | AI quality / Impact lab | Inspect quality gates and SLA measures; change cost assumptions to explore scenario economics. |

Use Overview → **Run isolated acceptance demo** for the full scripted journey (including a mock notification timeout, safe reconciliation and mock CRM receipt). It uses a fresh temporary SQLite database, injected mock receivers and no external network calls. It does not create or alter your workspace's cases.

## 3. Reproduce the acceptance result

From the repository:

```sh
python demo_scenario.py
python -m unittest discover -s tests -v
```

With Compose running, you can also run `docker compose exec workspace python demo_scenario.py`. The CLI exits nonzero on failed checks. The demo uses synthetic cases and scripted reviewer actions. It is not proof of actual customer results.

## 4. Configure optional capabilities

See [operations setup](runbook.md) and the [production boundaries](../README.md#production-readiness-and-limitations). In the default demo, external delivery, live LLM calls and external CRM writes are disabled. Optional credentials belong in your local process environment or hosting secret store, not in the repository. If testing real integrations, use authorized non-production endpoints and synthetic data. Never deploy the example Compose password/token publicly.

## Troubleshooting

- Port occupied? Stop the other local application, or configure a different host-side port and use that URL.
- No tickets in the review queue? Load sample tickets on Overview, or enter a new one in Customer intake. Already resolved sample tickets will not reappear as pending.
- API HTTP 401/403/503? Verify bearer token, matching scope and API environment configuration. The browser is usable without the API.
- Different browser/API data? Verify both processes resolve FDE_DB to the same local file (Compose does this automatically).
- Streamlit import missing? Install both requirements files in the Python environment you are actually using.
- After upgrading from a newer database schema to older code: stop; restore a compatible backup instead of forcing a downgrade.
