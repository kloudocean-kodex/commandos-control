# Remote deployment and recovery strategy — 2026-12-04

## Verified baseline
Owner terminal evidence: consolidated release 29a0d5a74ae31ac3548c34ac88ce0f246bbd2ff6 staged on Nexus, 54 tests OK, activation successful, prior runtime 450f23eefec4bd66c59d469f387bbd35ed973906 retained, timer active. Independent post-upgrade healthcheck job 11 passed (29 s creation-to-closure). Independent capabilities-demo job 10 passed in 100 seconds creation-to-closure; result https://github.com/kloudocean-kodex/commandos-execution/issues/10#issuecomment-7395347327. Synthetic integration only.

## Decision
Prefer a separate, small owner-enrolled release reconciler, inspired by OpenGitOps and ansible-pull. Existing public repositories remain public. Public job queue is not executable authorization, and the existing worker must not update itself during its polling process. Source/build approval is distinct from deployment authorization: trusted release-signing identity must be independent of ordinary repo write access. Pin exact release/artifact digest, intended node/channel, version/expiry and release policy. Validate signatures against independently enrolled trust, prevent replay/downgrade except explicit recovery, require verified CI and stage/test before activation, retain known-good version, report limited status, use locks and interruption recovery. Reuse standard git signature verification or mature update libraries rather than custom crypto. Keep signer secrets off public Git and away from ordinary worker. No arbitrary shell or root delegation. Keep owner recovery independent. No automated release approval or reconciler installed yet.

## Alternatives and research
- OCI Run Command: useful independent recovery/admin transport; official guide's supported image list omits Ubuntu, while Oracle Cloud Agent 1.61.0 (June 5 2026) release notes explicitly add Ubuntu snap support. Verify actual plugin version, availability and status on Nexus; IAM authorization, OS execution identity, cost/entitlement and bounded harmless command round trip before adoption. Agent identity is not the enrolled Ubuntu user. Do not grant blanket sudo or self-grant IAM. Cloud agent and command submission require their own permissions.
- OCI Bastion: documented free, time-limited SSH access; useful human recovery, not existing chat connector.
- Ansible pull: proven source-driven host configuration, locking and verify-commit; consider as fleet grows; no new daemon needed for one worker.
- Flux/OpenGitOps: established reconciliation pattern, including Morgan Stanley case study; do not install Kubernetes solely for this.
- TUF: mature signed update metadata, expiry and rollback protection; evaluate maintained client for future updater rather than claiming custom implementation equivalent.
- GitHub protected branches and public-repository artifact attestations: documented on Free; provenance is not independent release authorization. Verify existing rules and signer constraints before changes. No branch protection change in this milestone.
- Rundeck and Salt: proven node execution and fleet orchestration; evaluate when fleet size warrants overhead, not install yet.
- Cloudflare Access/Tunnel: optional authenticated access path, verify account plan, client compatibility and origin isolation; not a direct SSH connector in chat.
- OCI OS Management Hub: documented unavailable on Free Tier instances, not a solution for our current account.

## Acceptance gates
1. New fixed capabilities-demo and healthcheck independently confirmed.
2. Inspect native agent plugin in OCI console, no IAM/agent changes until target support and required scope confirmed.
3. Implement and test owner-enrolled signed release authorization separately from ordinary repo writes, immutable artifact verification, persistent sequence, crash recovery and rollback, opt-out/revocation.
4. Enroll isolated deployment process once through existing owner SSH or an independently verified native admin route; demonstrate harmless release dry run, then authorized bounded upgrade and recovery.
5. Verify actual deployed commit, runtime liveness and outcome, and preserve evidence. Test reboot and owner stop/start recovery.
6. Prioritize real provider and memory workloads over adding standalone frameworks. No additional expenditure, new repository or public credential exposure.

## Sources
- https://docs.oracle.com/en-us/iaas/Content/Compute/Tasks/runningcommands.htm
- https://docs.oracle.com/en-us/iaas/Content/Compute/Tasks/manage-plugins.htm
- https://blogs.oracle.com/cloud-infrastructure/oci-compute-run-command-without-ssh
- https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm
- https://docs.oracle.com/en-us/iaas/osmh/doc/getstarted.htm
- https://docs.ansible.com/projects/ansible/15/cli/ansible-pull.html
- https://github.com/open-gitops/documents/blob/main/PRINCIPLES.md
- https://fluxcd.io/blog/2026/03/stairway-to-gitops-morgan-stanley/
- https://theupdateframework.github.io/specification/latest/
- https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations
- https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches
- https://docs.rundeck.com/docs/manual/projects/node-execution/
- https://docs.saltproject.io/en/latest/topics/salt_system_architecture.html
- https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/use-cases/ssh/ssh-infrastructure-access/
