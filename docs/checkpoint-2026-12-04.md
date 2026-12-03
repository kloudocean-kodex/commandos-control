# CommandOS continuity checkpoint — 2026-12-04

## Purpose
Resume development from verified state, without relying on a single chat or repeating completed setup. This public document contains generic software status only; private operational details, credentials, logs, business data and raw archives remain outside Git.

## Verified baseline
- Core implementation installed: [450f23e](https://github.com/kloudocean-kodex/commandos-core/commit/450f23eefec4bd66c59d469f387bbd35ed973906).
- Owner terminal evidence: nine worker tests passed; systemd user timer is active and repeats after a 60-second inactive interval; job 6 ran successfully on the VM.
- Independently checked GitHub evidence: [job 6](https://github.com/kloudocean-kodex/commandos-execution/issues/6) is closed with [passed result](https://github.com/kloudocean-kodex/commandos-execution/issues/6#issuecomment-7394117019).
- OCI discovery using instance-principal authentication: seven read-only checks passed (compartments, subscribed regions, current-compartment instances, services and three limit categories). This does not prove actual free-tier remaining usage, billing, write permissions or all-region inventory.
- Local SQLite ledger and HTML/JSON dashboard snapshot implemented. Detailed OCI report stays on the VM.
- Worker supports fixed typed jobs: healthcheck, connectivity, inventory, dashboard-refresh, oci-discovery. No arbitrary shell or automatic source update is enabled.
- Public repositories are source and non-sensitive job-status transport only. No change to their visibility in this checkpoint.

## Resume order
1. Re-read live repositories and issue status; compare deployed commit and timer health to this checkpoint. Verify reboot/logout persistence and owner stop/start recovery if not already evidenced.
2. Reuse the existing public typed-job channel for synthetic and non-sensitive tasks. Extend tested job contracts and reviewed deployment; develop authenticated confidential data transport independently when needed. No additional private repository is a prerequisite.
3. Extend OCI adapter with real resource availability/usage and billing visibility where supported, distinguishing service limits, free allowances, usage and actual cost. Add scheduled local reports and dashboard integration. Never allocate paid resources without owner approval.
4. Build archive inventory and ingestion: preserve originals, checksums, manifests, source identifiers, versions, incremental processing, deduplication, failure tracking, searchable metadata and evidence-linked retrieval. Reconcile counts against raw sources rather than assuming summaries are complete.
5. Build HQ dashboard, provider registry, task queue, health/cost/usage monitoring, encrypted backups and restore verification. Add additional workers, retry/idempotency, cancellation and routing only as needed.
6. Add provider and business adapters one at a time; prefer official APIs, deterministic code and existing subscriptions. Add authorized browser automation and optional model routing only where useful. Measure outcomes, cost and quality; do not equate AI subscriptions with unlimited API credits.

## Operating principles
Normal ChatGPT chat is the preferred control surface. GitHub is versioned source/control, Nexus is persistent execution, private storage is operational memory, and deterministic software handles repeatable tasks without model calls. Use AI for reasoning, research and decisions where appropriate. Prefer free-first, portable, modular components; disclose costs, blockers and unverified assumptions. Keep evidence of completed work and the next executable action at each checkpoint. Do not claim perfect completeness, permanent uptime, or unrestricted remote access.

## Handoff
Read this checkpoint, the core README, control README and latest execution issues. Resume at the first unverified acceptance gate. Update the checkpoint after material milestones. This is not a complete historical chat export or a substitute for a private project knowledge archive.

## Phase 2 continuity verification
- New conversation independently retrieved all three repositories and submitted [healthcheck job 7](https://github.com/kloudocean-kodex/commandos-execution/issues/7). [Result](https://github.com/kloudocean-kodex/commandos-execution/issues/7#issuecomment-7394264933) passed; GitHub creation-to-closure interval 17 seconds. This verifies a fresh fixed-job round trip, not reboot persistence or deployed commit attestation.
- [Universal Bridge acceptance gates](universal-bridge-acceptance.md) committed. The original private-queue proposal was superseded by the repository visibility decision below. No runtime code changes made.

## Repository visibility decision — 2026-12-04
All existing repositories remain public during development and proof of capabilities. No fourth private repository is required. Reuse the existing execution transport for typed non-sensitive jobs, use synthetic fixtures for full workflow demonstrations, and keep sensitive data in access-controlled runtime storage. Confidential data retrieval remains a separate capability to prove, not a prerequisite for further implementation. See the revised [acceptance gates](universal-bridge-acceptance.md). No repository visibility changes, new infrastructure or expenditure authorized by this checkpoint.

## Phase 2 release staging implementation
- [Inventory job 8](https://github.com/kloudocean-kodex/commandos-execution/issues/8) passed on the existing Nexus worker; [result](https://github.com/kloudocean-kodex/commandos-execution/issues/8#issuecomment-7394493489), 19 seconds creation-to-closure. Detailed output remains local.
- [Release staging draft PR 1](https://github.com/kloudocean-kodex/commandos-core/pull/1), head `f102f1401809f5f6b026664200095c83cbbe784e`: local full-SHA staging of fixed v2 source files, compile checks, nonempty test suite, bounded subprocess, SHA-256 manifest, fail-closed publication and no overwrite. Seven new fixture tests passed locally. GitHub source/test blobs matched the local tested files (`2ec21506647343ab2440b153f0a50310f46905db`, `18c8e560cb5460607a44186aa6e692b9801211c5`). No main merge or VM activation. This is staging, not a remote updater; trusted reviewed code only, not sandboxed.
- Next: run complete suite and staging on target Linux ARM64, build health-gated activation/rollback with owner recovery, and prove controlled deployment. Current v2 bridge cannot install code remotely. Continue typed jobs, OCI usage and archive ingestion in parallel as appropriate. No new repos, paid resources or visibility changes.

## Phase 2 capability and resource intelligence — MAXIMUS
- [MAXIMUS draft PR 2](https://github.com/kloudocean-kodex/commandos-core/pull/2) head `abb09e0577b0ef108bec99b4dbd43a384c2f7387`: evidence-gated normalized integer quota evaluator, ten local fixture tests passed, published source/test blob hashes matched (`60d003a4ab0b0d8f71f3f3efe863662d65207b2a`, `0773ae7568142f86268176b5c77fd498a5583a50`). No live provider collector, cost verification, resource provisioning, or scheduler yet.
- [Research and lifecycle standard](https://github.com/kloudocean-kodex/commandos-core/blob/phase2/resource-intelligence/docs/maximus-resource-intelligence.md) records current OCI A1 allowance (2 OCPUs/12 GB), service opportunities and constraints, Fleet Application Management deprecation and May 1 2027 EOL, cross-platform optimization, and evidence rules. Daily usage and weekly research cadence proposed, not active.
- Added standard public GitHub hosted x64/ARM64 CI to release-staging branch at `e20d0497e583c8a6eef0cfb9978d37b2215e584e`. [Workflow run 47221000927](https://github.com/kloudocean-kodex/commandos-core/actions/runs/47221000927) completed successfully; both Ubuntu 24.04 architectures independently confirmed successful test steps. This proves hosted release-staging suite compatibility, not Oracle runtime activation or MAXIMUS CI.
- Next: integrate reviewed release branches, add health-gated activation and rollback, enroll target deployment path, and implement read-only OCI usage/availability and cost evidence collectors. No paid upgrades, new resources, visibility changes, or Nexus software activation in this milestone.

## UNIVERSAL and VISION — Phase 2
- [UNIVERSAL PR 3](https://github.com/kloudocean-kodex/commandos-core/pull/3): offline OpenAPI JSON catalog and bounded search; 12 new fixture tests and [hosted CI success](https://github.com/kloudocean-kodex/commandos-core/actions/runs/47222233662). Live Cloudflare connector spec discovery counted 3820 operations; identity and read-only account listing passed. This does not prove all endpoint permissions.
- [VISION PR 4](https://github.com/kloudocean-kodex/commandos-core/pull/4): actual offline Chromium fixture interaction and five evidence types, all digests checked; exact script blob `35c436470b7fbf28e6dfc27078083e698d36fe8f` verified. Development environment, not Oracle. Pure adaptive routing decisions and eight new tests; [hosted CI run](https://github.com/kloudocean-kodex/commandos-core/actions/runs/47223151691) successful at `03bebcdc5bb867a07276bfadeac497f24a327efe`. No actual automatic fallback execution or external browser sessions deployed. Cloudflare documented free browser allowance 10 minutes/day, account eligibility unverified.
- Prioritize consolidation of stacked PRs and controlled activation/rollback; real provider adapters, isolated browser runtime and private evidence retrieval remain pending. No repository visibility changes, paid services, or production runtime changes.
