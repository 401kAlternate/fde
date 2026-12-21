# Contributing

Issues and pull requests that improve the local FDE demo are welcome. Start with the [getting-started guide](docs/getting-started.md).

1. Describe the customer problem, expected behavior, and how to reproduce it using synthetic data.
2. Keep changes focused. Include or update tests, documentation, and explicit acceptance criteria.
3. Run `python -m unittest discover -s tests -v` and `python demo_scenario.py`.
4. Open a pull request and describe tests run, limitations, and any data or security impact.

When proposing integrations, use injected mock transports in tests. Never add real customer data or secrets. For security concerns see [SECURITY.md](SECURITY.md). Contributions are under the repository's MIT license.
