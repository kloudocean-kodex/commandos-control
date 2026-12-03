# Universal Bridge — Phase 2 acceptance gates

Status: proposed design; not deployed. Preserve the existing v2 worker and public source repositories. Public job transport is for synthetic, fixed read-only checks only.

## Transport decision
Prefer a dedicated private GitHub issue repository, using the existing connector and outbound HTTPS polling. Owner creates/enrolls it, scopes an expiring fine-grained token to that repository (Issues read/write, Metadata read), and grants the ChatGPT connector access. Do not publish secrets or raw logs even in private issues. Verify repository ID and private visibility on every poll before allowing detailed results. Separate requester and worker identities where supported; authorize immutable actor IDs, enforce strict schemas, expiry, replay protection and bounded output. No arbitrary shell or automatic deployment. Keep local private state authoritative; publish only explicitly allowlisted result fields.

## Acceptance gates
1. Fresh v2 healthcheck, installed commit verification and timer persistence across logout/reboot; owner-controlled recovery.
2. Verify private queue access by connector and worker; deny public or mismatched repository, unauthorized actors and expired/replayed requests.
3. Synthetic structured result round-trip, bounded size, output redaction, correlation ID, duplicate handling, failure and retry tests.
4. Review deployment via pinned commit, tests, rollback and owner recovery. Do not change existing worker until reviewed.
5. OCI read-only availability and usage; distinguish service limits, capacity, free allowances and actual billing. No provisioning or expenditure.
6. Private archive ingestion with original preservation, hashes, manifests, source-linked retrieval, deduplication, access boundaries, encrypted backup and restore tests.
7. Add adapters and workers only after identity, quota, cost, health, offboarding and audit gates pass.

## References
- https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens
- https://docs.github.com/en/rest/issues/issues
- https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api
- https://docs.oracle.com/en-us/iaas/Content/General/service-limits/view-tenancy.htm
- https://help.openai.com/en/articles/7260999-exporting-your-chatgpt-history-and-data

No credentials, private inventory or business data belong in this public document.
