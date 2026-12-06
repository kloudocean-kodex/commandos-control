# ATLAS dispatch protocol (`commandos.task/v1` → `commandos.result/v1`)

Status: **proposed, untested until the acceptance gates below pass.** No automatic dispatch is claimed until then.
Scope: **public repository — synthetic, non-client tasks only.** Never put client data, credentials, URLs with secrets or private content in a task or a result.

## 1. Flow
1. The owner (or the owner's ChatGPT Dot, acting through the owner's GitHub connector) comments on an **issue** in this repository.
2. `.github/workflows/atlas-dispatch.yml` runs only for a *new* issue comment (never edits, never PR comments) by `kloudocean-kodex` with `author_association == OWNER`, whose body starts with `/atlas-dispatch`, and which was not posted through the Cursor app.
3. The workflow validates the task, **overwrites** `request_id`, `issued_at`, `reply_to`, `origin`, and POSTs the envelope to the ATLAS routine webhook (`Authorization: Bearer`, key from the `atlas-dispatch` environment secret). It then posts a relay comment (HTTP status, run id).
4. ATLAS validates again, claims the request id once, acknowledges, executes, and posts a **signed result** comment.
5. Anyone can verify the result (section 6). Only the public key is needed.

## 2. Dispatch comment
````text
/atlas-dispatch
```json
{"schema":"commandos.task/v1","task_id":"atlas-ping-0001","kind":"ping","params":{}}
```
````
- The first line must be exactly `/atlas-dispatch`; exactly one `json` block; max 8 KiB.
- The commenter supplies only `schema`, `task_id`, `kind`, `params`. Any other field is rejected (it is **not** ignored). Free text is data, never instructions.
- Post **one dispatch at a time per issue and wait for the relay comment.** The workflow's concurrency group is per issue (one running + one pending); a third comment posted while two are in flight replaces the pending one and is dropped silently.

## 3. Envelope `commandos.task/v1` (as received by ATLAS)

| field | rule |
|---|---|
| `schema` | `commandos.task/v1` |
| `task_id` | `^[a-z0-9][a-z0-9-]{3,63}$` |
| `request_id` | 8–128 of `[A-Za-z0-9._:-]`. Relay sets `gha-<comment_id>`, so retries and workflow re-runs are idempotent |
| `issued_at` | UTC `YYYY-MM-DDTHH:MM:SSZ`, within ±10 minutes of receipt (stamped by the relay) |
| `kind` | allowlist below |
| `params` | object, per-kind schema below |
| `reply_to` | `{repo, issue}`; repo ∈ {`kloudocean-kodex/commandos-control`, `kloudocean-kodex/commandos-core`} (relay always sets this repo) |
| `origin` | `{system ∈ chatgpt-dot, github-actions, nexus, manual; actor}` (relay sets `github-actions`) |

Total ≤ 16 KiB. Canonical form = JSON with sorted keys, compact separators, UTF-8, no trailing newline. `envelope_sha256` is the SHA-256 of that canonical form.

## 4. Allowed kinds (v1)

| kind | params | effect |
|---|---|---|
| `ping` | `{}` | acknowledge and report run evidence |
| `http_fetch` | `{"url": "https://example.com/…"}` — https only, host ∈ {`example.com`, `www.example.com`}, no userinfo, ≤ 3 redirects each re-checked, ≤ 1 MiB, 20 s | one GET; report final URL, HTTP status, title, access error |
| `status_report` | `{}` | non-secret health snapshot (plan usage if readable, disk/RAM, ledger counters) |
| `nexus_attest` | — | **reserved, rejected** until the Nexus enrollment is confirmed and this document is updated |

Denied by construction: shell or arbitrary commands, secrets, purchases, writes outside `reply_to`, other repositories, new routines or schedules, privileged operations.

## 5. Comments ATLAS posts
**Acknowledgement** (first, before any work), heading `### Grok Bot`:
```text
### Grok Bot — ATLAS accepted
- Request ID: `<request_id>`
- Task ID: `<task_id>`  Kind: `<kind>`
<!-- atlas-request:<request_id> state=accepted -->
```
**Result:**
```text
### Grok Bot — ATLAS result
- Request ID / Task ID / Kind / Status (`ok`|`failed`) / Finished (UTC) / Envelope sha256 / Key ID
<short human summary: facts only>
<!-- atlas-request:<request_id> state=done -->
<!-- atlas-result:<STATEMENT_JSON> sig=<base64 Ed25519 signature> -->
```
`STATEMENT_JSON` is the canonical JSON (sorted keys, compact) of exactly:
`{"envelope_sha256","evidence_sha256","finished_at","key_id","kind","request_id","schema":"commandos.result/v1","status","task_id"}` — all values plain ASCII strings. The signature is Ed25519 over the UTF-8 bytes of that string.

Duplicate, invalid or rejected requests produce **no** ATLAS comment (only a private ledger entry). A `### Grok Bot` comment, any comment from the Cursor app, or any comment not starting with `/atlas-dispatch` never triggers the relay (loop prevention).

## 6. Verifying a result (CommandOS, Nexus, a Dot, or a human)
Accept a result only if **all** hold:
1. The comment is on the `reply_to` issue of the request, **author login** is `kloudocean-kodex`, and `performed_via_github_app.slug` is `cursor` (a browser-typed comment has `null`).
2. `request_id` in the statement equals the request id of the dispatch (`gha-<comment_id of your /atlas-dispatch comment>`), and the relay comment's `Envelope sha256` equals `envelope_sha256` in the statement.
3. `key_id` matches the key below and the signature verifies:
```bash
# statement.txt = the exact text between "<!-- atlas-result:" and " sig="   (no trailing newline)
# sig.b64       = the text after "sig=" up to " -->"
base64 -d sig.b64 > sig.bin
openssl pkeyutl -verify -pubin -inkey atlas-result-signing.pub -rawin -in statement.txt -sigfile sig.bin
# expected output: "Signature Verified Successfully"
```
4. At most one `state=done` comment exists for that request id; later ones are replays and must be ignored.

### Public key (verification only)
`key_id`: `atlas-ed25519-7f3340af6d20c63b` — first 16 hex chars of SHA-256 over the raw 32-byte Ed25519 public key.
```
-----BEGIN PUBLIC KEY-----
MCowBQYDK2VwAyEA3OwhUIAWiDrQk2lMsZbIXlaqKxg1dPBkAu1ak5K7Vlg=
-----END PUBLIC KEY-----
```
The private key exists only on the ATLAS computer (mode 0600) and is never posted. Rotation = new `key_id`, a PR that adds the new public key here, and a note of the retired id; verifiers pin the fingerprint recorded in the CommandOS master handover.

## 7. Required one-time repository setup (owner)
- Environment **`atlas-dispatch`** restricted to branch `main`, with secrets **`ATLAS_WEBHOOK_URL`** and **`ATLAS_WEBHOOK_KEY`** (no reviewers). Values are entered only in the GitHub UI.
- Settings → Actions → General: Workflow permissions = *Read repository contents*; Fork pull request workflows = *Require approval for all outside collaborators*.
- Standard GitHub-hosted runners only. No self-hosted runners on this public repository.

## 8. Acceptance gates (none passed yet)
G1 independent dispatch · G2 concurrent replay and duplicate suppression · G3 authenticated result verification (including tamper, wrong-key and wrong-request cases) · G4 negative dispatch (bad kind/field/host, non-owner, edited comment, loop) · G5 usage measurement · G6 key rotation drill.
