# Operator workflow

[Home](Home.md) · [Repository](https://github.com/401kAlternate/fde)

The dashboard has twelve named workspaces. Use the following sequence in the local demo or the hosted sandbox (when independently verified).

| Workspace | Operator action / evidence |
|---|---|
| Overview | Load three examples; run isolated acceptance demo |
| Customer configuration | Set fictional organization, owner, SLA and volume |
| Customer intake | Enter synthetic issue locally or choose a public preset |
| Review queue | Inspect incumbent/shadow, choose category, assign operator |
| Resolution desk | Resolve an approved case |
| Escalations | Manually scan SLA and inspect overdue work |
| Notifications | Inspect outbox and receipt; public mode uses mock receiver |
| CRM integration | Inspect resolved records, sync mock or authorized staging target |
| Audit trail | Inspect intake, approval, resolution events |
| AI quality | Review evaluation, stored provenance, fallback/worker state |
| Impact lab | Change assumptions and examine scenario economics |
| Deployment & demo | Review launch and benchmark information |

**Expected:** case transitions pending → routed → resolved, with one assignment and one outbox record per resolved case. Repeating a sample uses the same stable intake key. A non-pending case cannot be approved again. The public sandbox has only preset data; it is not a ticket system for real customers.

See [hosted walkthrough](https://github.com/401kAlternate/fde/blob/main/docs/hosted-demo.md) and [operator runbook](https://github.com/401kAlternate/fde/blob/main/docs/runbook.md).

