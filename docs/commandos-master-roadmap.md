# CommandOS master roadmap and acceptance contract
Date: 2026-12-04. Status: proposed engineering acceptance criteria; not a promise of delivery dates or current capabilities.

## Objective
A free-first, owner-controlled, modular automation ecosystem serving ProddyG and KloudOcean; Sixth Vision is a client. Preserve the three public repositories; keep secrets, private client information, raw operational results and personal archives in access-controlled storage. Use supported provider allowances, deterministic computation before model calls, and no additional paid spend without owner approval. Continuous evolution is an operating capability, not a claim of perfection.

## Evidence baseline
- Phase 2 Nexus runtime installed at 29a0d5a74ae31ac3548c34ac88ce0f246bbd2ff6 per owner terminal evidence; 54 target staging tests passed.
- Hosted CI: 72 tests passed on both architectures at c0a207f140d7bc6cd906533b2cc5dfad611dbc0d; staging still covers 54 tests: https://github.com/kloudocean-kodex/commandos-core/actions/runs/47293935130 .
- Federation read proof and negative ListInstances check passed: https://github.com/kloudocean-kodex/commandos-core/actions/runs/47293333871 .
- Live typed healthcheck #14 and OCI discovery #15 passed. #15 elapsed 77 seconds: https://github.com/kloudocean-kodex/commandos-execution/issues/15#issuecomment-7405426365 . No detailed entitlement report retrieved by this check.
- Release reconciliation coordinator exists and passed hosted CI, not enrolled or installed on Nexus. No federated native command submission proved.

## Release gates
| Gate | Deliverable | Acceptance evidence | State |
|---|---|---|---|
| G0 | Foundation | typed remote task round trip, actual cloud auth, cross-architecture CI | demonstrated |
| G1 | Persistent release/recovery | two reviewed releases installed without SSH, repeat same revision safely, forced bad candidate leaves/restores working runtime, reboot persistence, independent backup restore | pending |
| G2 | Universal execution | registry, typed operation contracts, durable queue, retries/idempotency, private result retrieval, authenticated API/MCP/CLI/browser routes, onboarding/offboarding tests | partial |
| G3 | Useful V1 | end-to-end client website audit, cloud entitlement report, qualified IT opportunity pipeline; scheduled execution and evidence, authenticated HQ, source-linked memory retrieval, measurable cost and owner intervention | pending |
| G4 | Organizational intelligence | multi-provider model routing, budgets and quotas, verified ingestion completeness, delegated workers, access isolation, evaluations and task reconciliation | pending |
| G5 | Ultimate operating system | multiple real departments, reliable recurring execution, measured business outcomes, continuous improvement proposals and reviewed deployment, independently verified recovery, comparative benchmark | pending |

G1 and private result transport are dependencies for unattended mutations and confidential business jobs, not a reason to block synthetic development or public-data pilots. No global percentage or guaranteed date: scope, provider access, tests and execution capacity determine readiness.

## Parallel workstreams
- RELEASE/NEXUS/RECOVERY: enroll independent release controller, immutable approved revisions, CI evidence, verified health/rollback/reboot, independent encrypted backup restore, OS maintenance and failure recovery.
- UNIVERSAL: discover MCP/OpenAPI capabilities, build provider-specific authorization adapters, normalized operation and result schemas, connectivity and negative tests, revoke access.
- MAXIMUS: actual entitlement vs trial vs paid allowance, usage/quotas, expiry, reclaim risk, resource budget, documented terms, reject unapproved cost.
- VISION: authorized browser sessions, Playwright structured evidence/screenshots, bounded timeouts, failure diagnostics; no bypassing provider access rules.
- MEMORY: inventory sources, export/import original archives, checksums, provenance, missing-item report, search and access boundaries.
- INTELLIGENCE: provider inventory, authorized model/API access, quota-aware routing, deterministic fallbacks, evaluation and context management; subscriptions do not imply API credits.
- HQ: authenticated status, job state and evidence, inventory, cost, failures, owner actions and operational controls.
- AI EMPLOYEES: role-specific tasks, durable schedules, delegation limits, quality criteria, escalation and outcome tracking.
- EVOLUTION: research evidence, candidate changes, regression evaluations, reviewed release and rollback, no unbounded autonomous privilege or spend.
- GROWTH/REVENUE: website audit, local SEO reporting, analytics/Search Console/GBP workflow, IT migration opportunities, outreach drafts, project delivery tracking; approved client data and authorized actions only.

## Proposed V1 measurement
Track task completion rate, end-to-end latency, manual interventions per routine task, actual cost, error reconciliation, evidence coverage, client outcomes and recovery test results. Require repeat execution, failure tests and source evidence before declaring a capability operational. Suggested pilot acceptance: three real workflows, each repeated successfully at least three times; one restart/recovery exercise; no unapproved spend; protected results. These are proposed thresholds, not measured results.

## Next concrete actions
1. Close release-controller enrollment gap and demonstrate actual update/recovery. The existing coordinator is not a scheduler and is outside the current release staging manifest.
2. Implement private result retrieval without requiring another repository.
3. Run public-data website audit and IT opportunity pilots alongside the core; connect authenticated client sources only after result isolation.
4. Measure against baseline, keep checkpoint and roadmap current, and expand integrations according to actual use cases rather than connector count.

## Research references
- OpenGitOps declarative/versioned/pulled/reconciled desired state: https://opengitops.dev/
- Google SRE production readiness and monitored rollout: https://sre.google/sre-book/evolving-sre-engagement-model/ and https://sre.google/sre-book/service-best-practices/
- MCP architecture: https://modelcontextprotocol.io/
- Anthropic composable agent workflows and evaluation: https://www.anthropic.com/research/building-effective-agents
