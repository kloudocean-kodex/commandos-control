# CommandOS Control

Generic control-plane software and documentation. This is a public repository, not a private job queue.

## Execution boundary

- Do not attach persistent self-hosted runners to this public repository.
- Never execute issue bodies, comments, pull request text, or untrusted workflow inputs as commands.
- Operational requests and results belong in an authenticated private channel.
- Validate job types, parameters, identity, authorization, expiry and replay protection before execution.
- Run jobs with minimal privileges, resource limits, timeouts, and auditable outcomes.
- Keep credentials, raw logs, private data, and infrastructure state out of Git.
- Require separately authorized deployment of reviewed worker code.

## Current status
See [next-session handover](docs/next-session-handover.md), [master roadmap](docs/commandos-master-roadmap.md), [expanded operating contract](docs/operating-contract.md), and [chronological checkpoint](docs/checkpoint-2026-12-04.md). Persistent typed execution, local SQLite/HQ, automatic approved release deployment and reboot persistence are demonstrated; isolated recovery rehearsal passed. Confidential transport, remote approval consumption, complete knowledge ingestion and broader business automation remain unfinished. Public source control is not a private execution or archive channel.

## Cost rule
Prefer included resources and standard libraries. No assumption of perpetual free hosting, free GPU capacity or unrestricted access from a consumer AI subscription. Check account quotas and billing before allocation. Never simulate activity to avoid provider reclamation.

## Integration contract
Every adapter declares identity, supported capabilities, request schema, timeouts, retries, idempotency, evidence, quota, cost model, permissions, health probe and revocation instructions. Separate deterministic execution from reasoning and retain an independent local owner recovery path.
