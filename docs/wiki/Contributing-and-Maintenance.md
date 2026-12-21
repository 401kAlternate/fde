# Contributing and maintenance

[Home](Home.md) · [Repository](https://github.com/401kAlternate/fde)

Relay is MIT-licensed; see [LICENSE](https://github.com/401kAlternate/fde/blob/main/LICENSE) and [CONTRIBUTING](https://github.com/401kAlternate/fde/blob/main/CONTRIBUTING.md). Use fictional data and never share keys, local DBs or personal records in public issues.

1. Clone or fork; create a focused working branch.
2. Reproduce the issue with a synthetic fixture or disposable database.
3. Add a test for the invariant, permission boundary or failing scenario.
4. Run the full test suite and demo acceptance script. Run Compose smoke for deployment changes.
5. Open a PR with problem, design tradeoffs, commands/results, risk, rollback and updated documentation.
6. Confirm CI passes before merge.

Update this wiki when API contract, data lifecycle, benchmarks or release gates change. Link primary evidence; label what is measured vs hypothetical. For security-sensitive findings follow [SECURITY](https://github.com/401kAlternate/fde/blob/main/SECURITY.md), not a public issue with exploit details. This repo is an educational portfolio and carries no production support warranty.

See [Testing and benchmarks](Testing-and-Benchmarks.md) and [Scaling roadmap](Scaling-Roadmap.md).

