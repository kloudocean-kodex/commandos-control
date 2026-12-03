# Universal Bridge — Phase 2 acceptance gates

Status: revised architecture decision; runtime changes not deployed.

## Repository visibility decision
Retain all existing CommandOS repositories as public during development and proof of capabilities. No additional private repository is a prerequisite. Reconsider visibility only after the owner reviews the demonstrated system. This supersedes the earlier dedicated private GitHub queue proposal.

## Transport decision
Reuse existing GitHub issue transport for authenticated, typed, non-sensitive requests and allowlisted public status results. Keep sensitive operational data, credentials, detailed logs, archives and business records in access-controlled runtime storage outside Git. Public jobs can reference pre-enrolled non-sensitive capability identifiers, not arbitrary URLs, commands, paths, credentials or customer records. Retain strict requester identity, repository identity, expiry, replay protection, bounded execution and output. Never attach persistent privileged self-hosted Actions runners to public repositories or execute untrusted issue/PR content. Deploy reviewed pinned releases through an independently authorized deployment path. A separate authenticated data channel for confidential requests/results may be built using existing infrastructure; a private GitHub repository is optional, not required. Do not assume connector compatibility or free capacity before testing.

## Acceptance gates
1. Verify fresh fixed-job round trip (job 7 passed); verify installed commit, timer persistence across logout/reboot and owner stop/start recovery.
2. Extend typed request/result contracts with synthetic fixtures, explicit allowed public fields, correlation IDs, size bounds, expiry, repository and actor checks, duplicate/retry handling and negative tests.
3. Review pinned-release deployment, rollback and owner recovery; do not replace the running worker with untested code.
4. Extend read-only OCI availability, usage and billing discovery. Distinguish service limits, capacity, free allowances and actual billing; no new expenditure or provisioning without approval.
5. Build local archive ingestion and search with synthetic records first; preserve originals, hashes, manifests, provenance, deduplication, access controls, backup and restore tests. Keep confidential archives off public GitHub.
6. Develop an authenticated confidential result channel only when needed for real data, using existing authorized infrastructure first. Prove caller access and revocation before real confidential transfers. This does not block synthetic end-to-end demonstrations or development of other subsystems.
7. Add provider registry, HQ dashboard, workflow orchestration, adapters and additional workers with identity, quota, cost, health, offboarding and audit tests. Prove a complete synthetic business workflow before live client actions.

## References
- https://docs.github.com/en/repositories/creating-and-managing-repositories/about-repositories
- https://docs.github.com/en/actions/reference/security/secure-use
- https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api
- https://docs.github.com/en/get-started/learning-to-code/storing-your-secrets-safely
- https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm

No secrets, private inventory or business data belong in this public document.
