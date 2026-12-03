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

## Status

Design foundation only. No worker or execution transport has been deployed. Public repository access does not grant access to any compute resource.


# CommandOS Control Plane

## Goal
One conversational control surface, provider-independent execution, deterministic jobs by default, and portable state. Public source repositories are supported during development; no real credentials, customer data or raw operational results belong in public issues or Git history.

## System map
| Layer | Selected foundation | State |
|---|---|---|
| Conversational interface | ChatGPT GitHub connector | Verified for creating and reading jobs |
| Source control | GitHub core/control/execution repositories | Verified |
| Initial transport | GitHub issues, fixed typed requests | v1 round trip verified; v2 pending live test |
| Worker | OCI Linux / Python / systemd | VM and Python verified; timer code implemented |
| Job state | SQLite local ledger | v2 implemented, pending live test |
| Local dashboard | HTML + JSON snapshots | v2 implemented, pending live test |
| Cloud control | Official provider APIs, OCI CLI/SDK, instance principals | Planned |
| Infrastructure as code | OpenTofu or provider-native tooling, evaluated per provider | Planned |
| Automation | systemd for local recurring jobs; evaluate n8n/other tools when needed | Local timer implemented |
| Integrations | Versioned capability adapters, native APIs, scoped credentials | Planned |
| Durable knowledge | Source-linked archive + searchable metadata, private storage | Planned |
| Model routing | ChatGPT, other authorized interfaces; APIs only with approved budgets | Planned |
| Backup and recovery | Encrypted backups, restore tests, independent failure domain | Planned |
| Multi-worker dispatch | Explicit worker routing, claims, retries, dead letter and cancel | Planned |
| HQ dashboard | Health, jobs, providers, quotas, costs, alerts, audit, integrations, backups | Local first snapshot implemented; full dashboard planned |

## Acceptance gates
1. Verify a timer-driven second job without manual Python execution.
2. Verify restart/logout persistence and predictable stop/start behavior.
3. Add read-only OCI identity and inventory; compare current account quotas to official Free Tier terms.
4. Add monitored provider adapters one at a time, with actual inventory, evidence, rate limits, scope, cost, health and offboarding.
5. Introduce authenticated operational request/result transport for confidential workloads and bounded mutation actions, independently of public code visibility.
6. Add dashboard data sources, reliable job routing, retries, cancellation and recovery. Test backups before using for critical business operations.
7. Add durable archive ingestion, business workflows, and optional AI adapters only when justified.

## Cost rule
Prefer included resources and standard libraries. No assumption of perpetual free hosting, free GPU capacity or unrestricted access from a consumer AI subscription. Check account quotas and billing before allocation. Never simulate activity to avoid provider reclamation.

## Integration contract
Every adapter declares identity, supported capabilities, request schema, timeouts, retries, idempotency, evidence, quota, cost model, permissions, health probe and revocation instructions. Separate deterministic execution from reasoning and retain an independent local owner recovery path.
