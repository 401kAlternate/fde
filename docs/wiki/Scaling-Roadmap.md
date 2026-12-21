# Scaling roadmap

[Home](Home.md) · [Repository](https://github.com/401kAlternate/fde)

## Field-to-product

The local pilot uses SQLite/WAL and a same-host worker by design: simple reproducible deployment. SQLite supports one writer at a time and is not suitable for shared network-mounted multi-host service storage. Before expanding, establish real customer requirements rather than adding infrastructure purely for portfolio optics.

| Stage | Proposed work | Exit evidence |
|---|---|---|
| Quality | Representative holdout, model comparison, reviewer study | Signed accuracy/recall and latency gate |
| Data | PostgreSQL migration, tenant-aware keys, schema and backfill strategy | Migration, race and rollback tests |
| Worker | Distributed claim/fencing, supervision and recovery | Multi-host fault-injection and load tests |
| Security | Individual identity, tenant authorization, secrets, retention | Cross-tenant denial, review and restore drill |
| Operations | Monitoring, alerts, SLOs, staging receiver | Failover/recovery and delivery evidence |
| Customer | Representative pilot and training | Sponsor-signed acceptance and measured adoption |

The observed single-host benchmark is a baseline, not a multi-host capacity forecast. Validate each migration under a real workload, keep rollback path, and measure unit economics. See [current roadmap](https://github.com/401kAlternate/fde/blob/main/docs/scaling-roadmap.md).

