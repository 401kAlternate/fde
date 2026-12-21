# Security scope and responsible reporting

Relay is a synthetic, single-organization engineering demonstration. It is not suitable for production or handling real personal/customer data. See the [README](README.md#production-readiness-and-limitations) for known gaps.

- Run locally, bind ports to loopback, and use synthetic data only. For public hosting use the explicit [public sandbox](docs/hosted-demo.md) mode, which isolates browser sessions and disables live external sends. It is not production tenant isolation.
- The example Compose token is intentionally public; never use it outside the local isolated demo.
- Never commit secrets, tokens, SQLite files, or customer tickets.
- External receivers should enforce idempotency. Unknown delivery outcomes require reconciliation rather than blind retries.
- Do not publish credentials or exploit details in public GitHub issues. If private vulnerability reporting is enabled, use the repository's Security tab; otherwise seek a private contact channel with the maintainer before providing details.

No security certification or production support commitment is implied.
