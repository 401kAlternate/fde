# Public recruiter sandbox

**Purpose:** a zero-credential, interactive synthetic demonstration, not a real customer environment. The local Docker/Python pilot remains available for engineering evaluation.

## Open the public application

[Open the live recruiter sandbox](https://fde-ctox.onrender.com/). Free-tier Render can take a minute to wake up; wait for Streamlit rather than entering credentials.

**Observed on December 22, 2026:** GitHub deployment history linked this URL to main commit `1c119f77b7dbe9e5435a82969db132a4066f6c74`. In the browser, the app reported commit `1c119f77b7db`, displayed the public-mode marker and all 12 workspace choices, and the isolated acceptance demo returned **all checks passed**. Loading the three sample tickets yielded three pending cases, and the Review queue listed the three tickets with rule and shadow suggestions. This is a limited live UI smoke test, not a measured uptime, cross-session isolation, live external integration or full manual lifecycle test. Later auto-deploys may display a different commit. The complete local CI suite is independently verified in [116-test CI, December 22](https://github.com/401kAlternate/fde/actions/runs/51006509144).

### Follow-up live acceptance (December 22, 2026)

At displayed commit `fde93afed533` (the previously verified main code), two fresh tabs of the same browser opened separate Streamlit sessions. The following checks were observed directly in the public UI:

| Check | Observed result |
|---|---|
| Separate app sessions | Session A: three pending tickets; newly opened session B: zero |
| Human approval and routing | A refund sample routed as billing to Demo operator |
| Resolution | Synthetic resolution recorded; no money moved |
| Notification | Local mock receipt showed attempt 1 accepted |
| CRM | Mock external ID and attempt 1 accepted |
| Lifecycle audit | Intake, approved, resolved events for the same synthetic ticket |
| Reset isolation | Before reset A: two pending, one resolved, one notification queued; B: three pending, distinct case IDs. Reset A: all four counters zero; B reopened its review queue and retained three cases. |

No live providers were used. This verifies one manual synthetic lifecycle and two independent Streamlit sessions in one browser, not authentication, production tenancy, every fault path, multi-browser/load isolation or uptime. CI on the subsequent interview-lab PR passed [123-test CI, December 22](https://github.com/401kAlternate/fde/actions/runs/51013936786) including the original four exercises and new six-check SLA rehearsal; the code was merged to main.

## Deploy to Render

The root `render.yaml` declares a free Python web service for the Streamlit application with `RELAY_PUBLIC_DEMO=1` and a liveness health check. In Render, create or sync a Blueprint from the GitHub repository. An existing Render web service running `dashboard.py` also automatically selects public mode on deployments where Render provides its standard `RENDER=true` runtime flag. It is not necessary to expose the FastAPI service publicly. If using another host, explicitly set `RELAY_PUBLIC_DEMO=1` before serving the browser application.

Render's Blueprint configuration is source code, not proof of an actual deployment. Recheck the real URL and displayed commit after every redeploy.

## Recruiter walkthrough (five minutes, no login or installation)

1. [Open the live recruiter sandbox](https://fde-ctox.onrender.com/). Verify the side navigation says **Public sandbox · session-local synthetic data**.
2. Choose **Customer configuration** and select a fictional organization and owner; configure SLA and volume.
3. Select **Customer intake**, choose a preset sample and submit; repeat the exact sample to demonstrate integration retry idempotency. Alternatively load all three examples from Overview with one click.
4. Choose **Review queue**, inspect the rule and offline shadow prediction, choose a category and assign a preset demo operator.
5. In **Resolution desk**, select a synthetic resolution. Relay records an outbox event as part of resolution.
6. In **Notifications**, click **Send to mock receiver**. Verify the local receipt. No external notification is sent.
7. In **CRM integration**, click **Sync to mock CRM**. Verify the mock external ID.
8. Inspect **Audit trail**, **AI quality**, and **Impact lab**. The frozen AI quality gate remains unmet; projected business value is scenario arithmetic.
9. From Overview, run the nine-check isolated acceptance demo, then optionally **Reset my demo** in the sidebar. Reset deletes only the current sandbox's database. The scripted demo uses another temporary database and does not modify your interactive session.

## Isolation and limits

Public mode ignores FDE_DB and does not honor external provider, webhook or CRM settings in the browser. Each Streamlit session owns a temporary SQLite directory; no data is carried across independent sessions. Three fixed sample intake keys bound persisted tickets per session. Preset customer, operator and resolution strings replace free-text inputs. No individual identity, customer tenant isolation, rate limiting or production availability is claimed. Session data may disappear on refresh/reconnect, restart or host eviction; this is a disposable sandbox, not a durable service. The temporary directory is cleaned up when its session object is released or the visitor resets; abrupt process termination can leave temporary files until host cleanup.

The same host can still run local-mode code in a separate process if explicitly configured off Render; never publish a local-mode instance as a public data service. The underlying local API and worker are not part of the public-hosted demo deployment.

## Hosted release checklist

- Verify the real public URL loads, including the sidebar public-mode marker.
- Compare the displayed deployed commit (Render exposes RENDER_GIT_COMMIT) with the intended main commit.
- Open two independent browser sessions, load samples in one, confirm the other has no tickets.
- Resolve a sample, inspect mock notification and CRM receipts, then reset only your session.
- Check the latest CI run (full suite and local Compose). CI does not certify public host capacity or production readiness.

See [the Render environment documentation](https://render.com/docs/environment-variables) for hosting-provided flags. The repository tracks the deployable source; re-run live acceptance after each deployment.
