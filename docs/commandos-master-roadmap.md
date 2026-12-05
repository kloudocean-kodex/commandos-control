# CommandOS master roadmap and acceptance contract
Date: 2026-12-04. Status: proposed engineering acceptance criteria; not a promise of delivery dates or current capabilities.

## Objective
A free-first, owner-controlled, modular automation ecosystem serving ProddyG and KloudOcean; Sixth Vision is a client. Preserve the three public repositories; keep secrets, private client information, raw operational results and personal archives in access-controlled storage. Use supported provider allowances, deterministic computation before model calls, and no additional paid spend without owner approval. Continuous evolution is an operating capability, not a claim of perfection.

## Evidence baseline — December 5, 2026
- Live Nexus runtime 2823d1348c8d6be792f70e9fb5dfacd7e6b49b3e; timer-only second release, reboot persistence and HQ tracking demonstrated.
- Golden boot-volume backup available; isolated on-target failed candidate restoration passed. Actual production failure, independent boot restoration and cross-provider DR not demonstrated.
- Latest previously verified CI 102 development / 56 staged tests on both architectures: https://github.com/kloudocean-kodex/commandos-core/actions/runs/47518619406 .
- Protected approval workflow run 47517991614 passed; actual API evidence review comment empty and rejected by validator; read-only evidence rehearsal 47518619353 passed. No live remote approval consumption.
- Typed OCI discovery job 24 passed; detailed usage, billing and entitlement unverified.
- Public homepage GrowthEngine pilot passed; daily default-branch schedule registered, first push-triggered run 47518732795 passed; clock-triggered repeat unverified.
- Scoped OCI federation read proof; owner native Run Command administration demonstrated separately. No general external write entitlement assumed.
- MEMORY archive inventory candidate 09a1545130cb75b3307abb32a602925cc5057c36 committed; CI status recorded separately. No real archive imported.

## Release gates
| Gate | Deliverable | Acceptance evidence | State |
|---|---|---|---|
| G0 | Foundation | typed remote task round trip, actual cloud auth, cross-architecture CI | demonstrated |
| G1 | Persistent release/recovery | two reviewed releases installed without SSH, repeat same revision safely, forced bad candidate leaves/restores working runtime, reboot persistence, independent backup restore | advanced; independent restore and remote authorization pending |
| G2 | Universal execution | registry, typed operation contracts, durable queue, retries/idempotency, private result retrieval, authenticated API/MCP/CLI/browser routes, onboarding/offboarding tests | partial |
| G3 | Useful V1 | end-to-end client website audit, cloud entitlement report, qualified IT opportunity pipeline; scheduled execution and evidence, authenticated HQ, source-linked memory retrieval, measurable cost and owner intervention | first public pilot; full acceptance pending |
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
1. Complete durable remote approval consumption and private result transport; retain independently authorized local recovery.
2. Verify backup restore, actual entitlements, billing and scheduled job evidence.
3. Import private knowledge in batches, test retrieval and provenance; activate recurring client growth, request processing and IT opportunity pilots.
4. Expand authorized browser, model router and client workflow integrations through measured acceptance.
5. See [expanded operating contract](operating-contract.md) for the complete cross-subsystem requirements.

## Research references
- OpenGitOps declarative/versioned/pulled/reconciled desired state: https://opengitops.dev/
- Google SRE production readiness and monitored rollout: https://sre.google/sre-book/evolving-sre-engagement-model/ and https://sre.google/sre-book/service-best-practices/
- MCP architecture: https://modelcontextprotocol.io/
- Anthropic composable agent workflows and evaluation: https://www.anthropic.com/research/building-effective-agents
