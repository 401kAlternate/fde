# Deployment and public sandbox

[Home](Home.md) · [Repository](https://github.com/401kAlternate/fde)

## Two supported modes

| Mode | Storage | Integrations |
|---|---|---|
| Local Python / Compose | Dedicated SQLite, persistent named volume in Compose | Off by default; staging endpoints only with consent |
| Public Streamlit on Render | Independent temporary database per browser session | Preset input, mock CRM and notification only |

[render.yaml](https://github.com/401kAlternate/fde/blob/main/render.yaml) declares the Streamlit service and public-mode flag. Hosting source is prepared; **a verified live Render URL and acceptance run have not been recorded**. Create/sync the blueprint in your own Render account; verify public mode, URL and deployed commit. Do not publish the local Compose token or expose the API as part of the public sandbox.

## Public acceptance checklist

- Two independent browser sessions: load samples in one; the other remains empty.
- Load three preset cases; repeated intake does not duplicate them.
- Approve, resolve, send to mock receiver and sync to mock CRM.
- Inspect receipts and reset only the current sandbox.
- Check the deployed commit and nine-check acceptance demo.

The temporary database may disappear on refresh/reconnect, eviction or restart; no tenant-level production isolation or availability claim. See [hosted-demo](https://github.com/401kAlternate/fde/blob/main/docs/hosted-demo.md), [local setup](https://github.com/401kAlternate/fde/blob/main/docs/getting-started.md).

