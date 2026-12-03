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
