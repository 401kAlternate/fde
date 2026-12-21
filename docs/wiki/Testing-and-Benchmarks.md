# Testing and benchmark evidence

[Home](Home.md) · [Repository](https://github.com/401kAlternate/fde)

## Reproduce from repository root

```sh
python -m unittest discover -s tests -v
python demo_scenario.py
python shadow_evaluation.py
python concurrent_benchmark.py --cases 1000 --clients 20 --require-pass
python worker_benchmark.py --cases 1000 --workers 4
```

The scripted demo checks nine criteria including retry-safe intake, shadow inference, simulated SLA escalation, human decisions, ambiguous delivery recovery, mock CRM and audit. CI exercises tests, Docker and Compose smoke; inspect the current [CI runs](https://github.com/401kAlternate/fde/actions/workflows/ci.yml) for the latest commit rather than treating an older result as current.

| Recorded experiment | Result | Scope |
|---|---|---|
| Concurrent intake retries | 12 requests, one case and job | Local test |
| Capacity benchmark | 10,000 cases; 30,000 HTTP requests; p95 90.8 ms; no failures/lost acknowledgments | Local loopback, 20 clients, synchronous shadow |
| Worker benchmark | 1,000 jobs; 0.970 s drain; zero dead | Four same-host processes |
| Shadow challenge | 38/45 vs rules 19/45 | Synthetic, below gate |

The 10,000-case run took 89.817 seconds, and verified rows, audit order, assignments, outbox and SQLite integrity. The p95 threshold of 500 ms is the project's provisional local gate, not an industry benchmark. No WAN, cloud latency, real human handling time or external delivery included. See [capacity report](https://github.com/401kAlternate/fde/blob/main/docs/capacity-benchmark.md), [worker report](https://github.com/401kAlternate/fde/blob/main/docs/background-worker.md) and [raw JSON reports](https://github.com/401kAlternate/fde/tree/main/docs/benchmarks).

