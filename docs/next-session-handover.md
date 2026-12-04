# CommandOS next-session handover — 2026-12-04

## Read first
- [Master roadmap and acceptance contract](commandos-master-roadmap.md)
- [Permanent technical checkpoint](checkpoint-2026-12-04.md)
- Repositories: https://github.com/kloudocean-kodex/commandos-core ; https://github.com/kloudocean-kodex/commandos-control ; https://github.com/kloudocean-kodex/commandos-execution .
- Read current branch heads, open work, relevant source files, actual CI and execution evidence before modifying anything. The technical checkpoint is chronological; later results supersede earlier pending states. Recover relevant project chat history and document unavailable sources explicitly.

## Last recorded evidence
- Nexus01 Ubuntu ARM64, 2 OCPUs, 12 GB RAM, 100 GB storage. Installed Phase 2 revision 29a0d5a74ae31ac3548c34ac88ce0f246bbd2ff6 per owner evidence; 54 staged tests passed and timer active at installation. Refresh live state.
- Phase 3 development branch phase3/native-api-proof, 72 development tests and 54 staging tests passed on hosted CI run 47293935130; verify current head before use.
- GitHub OIDC to OCI RPST exchange and scoped signed GetInstance succeeded; ListInstances denied in run 47293333871. This is not general federated administrator authorization.
- Native OCI Run Command root execution was demonstrated by owner; separate from external federated read proof.
- Typed healthcheck #14 passed; OCI discovery #15 passed in 77 seconds, no detailed entitlement report retrieved.
- scripts/reconcile_release.py exists, tested in hosted CI, but not installed, scheduled or included in the existing staging manifest. It is not yet an unattended release controller.

## Resume immediately
1. Implement persistent release enrollment/reconciliation using the existing worker and reviewed immutable release states, retaining independent owner-authorized recovery. Verify actual update, same-revision idempotence, failed-candidate rollback and restart persistence. Avoid unnecessary manual steps; request only missing authorization or access.
2. Implement access-controlled result retrieval and independent backup/restore. Keep all three existing repositories public; no fourth repo required. No raw secrets, personal archives or client data in public repositories/issues/logs.
3. Parallelize public-data website audit, IT opportunity research and MAXIMUS entitlement audit pilots. Integrate real authorized sources and verify results before labeling workflows operational.
4. Continue UNIVERSAL, VISION, MEMORY, INTELLIGENCE, HQ, task scheduling, AI employees, EVOLUTION, GrowthEngine and Revenue Engine as specified in master roadmap. Use supported APIs, MCP, CLI, browser, cloud/local workers and mature open-source tools. Research actual allowances, terms, quota, cost and trial expiry; no additional spend without owner approval. Model subscriptions are not assumed to grant API access.
5. For MEMORY, inventory conversations/files/attachments and research across authorized sources; preserve originals, hashes, provenance, counts, missing imports and access boundaries. A checkpoint is not a complete chat archive.
6. Keep permanent evidence and acceptance gates current. Distinguish design, implementation, CI pass, deployment and live repeatable operation. No arbitrary completion percentage, world-best claim or guaranteed delivery date without evidence.

## Operating objective
Build an owner-controlled, free-first, interoperable, continuously improving digital organization for ProddyG and KloudOcean (Sixth Vision is a client). Maximize legitimate use of existing platforms, reduce repetitive interventions, deterministic computation before AI, measurable business results before architectural perfection. Never redo completed work unnecessarily. Keep the original chats; use this handover, master roadmap and checkpoint together. This document contains no credentials and does not archive the full conversation.
