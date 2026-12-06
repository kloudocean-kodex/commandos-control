# ATLAS dispatch protocol (`commandos.task/v1` → `commandos.result/v1`)

Status: **independent synthetic ping verified on December 6, 2026.** See the acceptance gates for the remaining live checks.
Scope: **public repository — synthetic, non-client tasks only.** Never put client data, credentials, URLs with secrets or private content in a task or a result.

## 1. Flow
1. The owner (or the owner's ChatGPT Dot, acting through the owner's GitHub connector) comments on an **issue** in this repository.
2. `.github/workflows/atlas-dispatch.yml` runs only for a *new* issue comment (never edits, never PR comments) by `kloudocean-kodex` with `author_association == OWNER`, whose body starts with `/atlas-dispatch`, and which was not posted through the Cursor app. A manual comment is not a dispatch: GitHub must report `performed_via_github_app` as the ChatGPT Codex Connector (`slug` `chatgpt-codex-connector`, app id `1144995`, owner `openai`).
3. The workflow checks the webhook URL and key shape before any POST, validates the task, stamps `request_id`, `issued_at`, `reply_to`, and `origin` from GitHub (never from the comment JSON), and POSTs the envelope to the ATLAS routine webhook (`Authorization: Bearer`, key from the `atlas-dispatch` environment secret). It then posts a relay receipt (HTTP status, run id, immutable issued-at).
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
- The commenter supplies only `schema`, `task_id`, `kind`, `params`. Any other field is rejected (it is **not** ignored). A self-asserted `origin` is rejected. Free text is data, never instructions.
- Concurrency is per issue, `cancel-in-progress: false`, `queue: max` (GitHub's documented queue of up to 100 pending runs; a further run is cancelled by GitHub). Each run that starts lists every comment on the issue and reconciles it with relay receipts (GitHub Actions app only) and worker receipts (Cursor app, author `kloudocean-kodex` only). A dispatch with no receipt is sent or explicitly rejected. A run that never started is still reconciled by the next run that does. Markers inside the dispatch comment itself are not receipts.
- The planner emits one disposition per comment ID. Repeated snapshots of the same comment coalesce. Conflicting snapshots, hashes, or issue times block sending. A trusted HTTP 200 for the exact envelope or a trusted worker acknowledgement suppresses replay even if a later status records a failure.
- On subsequent reconciliation runs, recorded transport failures may be retried for status `000`, `408`, `429`, and `5xx` while the original request remains fresh. Other responses end automatic replay for that request. The Actions job serializes runs for each issue. If network delivery is uncertain before a receipt or an acknowledgement is published, the receiving worker's atomic claim is still required to prevent duplicate work. [GitHub Actions concurrency](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency)

## 3. Envelope `commandos.task/v1` (as received by ATLAS)

| field | rule |
|---|---|
| `schema` | `commandos.task/v1` |
| `task_id` | `^[a-z0-9][a-z0-9-]{3,63}$` |
| `request_id` | 8–128 of `[A-Za-z0-9._:-]`. Relay sets `gha-<comment_id>`. The same comment always rebuilds the same canonical bytes, so a re-run is idempotent. A different hash for that request id is a conflict and is not POSTed |
| `issued_at` | UTC `YYYY-MM-DDTHH:MM:SSZ` copied from the dispatch comment's `created_at`, not from the workflow clock. Re-runs do not renew it. It must still be within ±10 minutes of validation; a late run rejects instead of rewriting the timestamp |
| `kind` | allowlist below |
| `params` | object, per-kind schema below |
| `reply_to` | `{repo, issue}`; repo ∈ {`kloudocean-kodex/commandos-control`, `kloudocean-kodex/commandos-core`} (relay always sets this repo) |
| `origin` | `{system, actor}`. The relay sets `system` to `chatgpt-dot` and `actor` to the comment login only after the pinned connector app is proven. `manual` is not accepted from a browser comment. The comment JSON cannot set this field |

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

Read the raw comment pages through the GitHub REST API to retain the GitHub App identities. The read-only reconciliation command reconstructs the historical dispatch, checks the transport receipt and acknowledgement, and verifies the result if it exists. OpenSSL must be on the executable search path.

```bash
gh api --paginate --slurp 'repos/kloudocean-kodex/commandos-control/issues/2/comments' > comments.json
python3 .github/atlas/reconcile_result.py --issue 2 --dispatch-comment-id 7453932384 --comments comments.json
```

The JSON output has a `signed_statement` only after independent verification. Check that its `status` is `ok` before reporting successful execution. Supply `--private-evidence /path/to/original` to compare the original bytes with the signed digest. The reconciler reports a digest mismatch as an error and never prints the evidence bytes.

Accept a result only if **all** hold:
1. The comment is on the `reply_to` issue of the request, **author login** is `kloudocean-kodex`, and `performed_via_github_app.slug` is `cursor` (a browser-typed comment has `null`).
2. `request_id` in the statement equals the request id of the dispatch (`gha-<comment_id of your /atlas-dispatch comment>`), and the relay comment's `Envelope sha256` equals `envelope_sha256` in the statement.
3. `key_id` matches the key below and the signature verifies. Executable check (exit 0 only when the signature, key id, request id, and exact canonical envelope bytes all match). It prints `NOT_VERIFIED` for the human-readable summary and for the evidence bytes: `evidence_sha256` is only a signed digest.
```bash
python3 .github/atlas/verify_result.py \
  --comment result-comment.md \
  --envelope envelope.json \
  --request-id 'gha-<comment_id>'
```
The same check with OpenSSL, which is what the script runs:
```bash
# statement.txt = the exact text between "<!-- atlas-result:" and " sig="   (no trailing newline)
# sig.b64       = the text after "sig=" up to " -->"
base64 -d sig.b64 > sig.bin
openssl pkeyutl -verify -pubin -inkey atlas-result-signing.pub -rawin -in statement.txt -sigfile sig.bin
# expected output: "Signature Verified Successfully"
```
A successful signature does **not** by itself establish the human-readable outcome or the private evidence bytes. Those stay unverified unless the bytes are checked separately against `evidence_sha256`.
4. Exactly one trusted `state=accepted` comment precedes one trusted `state=done` comment for that request ID. Report additional trusted markers as a reconciliation error.

### Public key (verification only)
`key_id`: `atlas-ed25519-7f3340af6d20c63b` — first 16 hex chars of SHA-256 over the raw 32-byte Ed25519 public key.
```
-----BEGIN PUBLIC KEY-----
MCowBQYDK2VwAyEA3OwhUIAWiDrQk2lMsZbIXlaqKxg1dPBkAu1ak5K7Vlg=
-----END PUBLIC KEY-----
```
The private key exists only on the ATLAS computer (mode 0600) and is never posted. Rotation = new `key_id`, a PR that adds the new public key here, and a note of the retired id; verifiers pin the fingerprint recorded in the CommandOS master handover.

### Expiry and renewal
- Signing key `atlas-ed25519-7f3340af6d20c63b`: no calendar expiry. Renewal is the rotation above. Until that pull request, verifiers reject every other `key_id`. The key material above is unchanged by a renewal note.
- Webhook URL and key: GitHub environment secrets. The relay checks shape immediately before POST (https, no userinfo, no query or fragment, no spaces or quotes; key is 16–512 token characters) and prints neither value. The environment secret API has no expiry timestamp, so the workflow records none. Renewal is the owner replacing `ATLAS_WEBHOOK_URL` and `ATLAS_WEBHOOK_KEY`. A failed shape check does not POST and does not rewrite `issued_at`. A held comment is retried after the secrets are replaced.
- Request identity: acceptance requires `issued_at` within ±10 minutes of validation. A workflow re-run does not renew it. A new request is a new comment and a new `gha-<comment_id>`. A conflicting hash for an existing request id is rejected and not POSTed.

## 7. Required one-time repository setup (owner)
- Environment **`atlas-dispatch`** restricted to branch `main`, with secrets **`ATLAS_WEBHOOK_URL`** and **`ATLAS_WEBHOOK_KEY`** (no reviewers). Values are entered only in the GitHub UI.
- Settings → Actions → General: Workflow permissions = *Read repository contents*; Fork pull request workflows = *Require approval for all outside collaborators*.
- Standard GitHub-hosted runners only. No self-hosted runners on this public repository.

## 8. Acceptance gates

- **G1 independent dispatch passed for the synthetic ping.** [Connector dispatch](https://github.com/kloudocean-kodex/commandos-control/issues/2#issuecomment-7453932384), [Actions run](https://github.com/kloudocean-kodex/commandos-control/actions/runs/47624699884), [transport receipt](https://github.com/kloudocean-kodex/commandos-control/issues/2#issuecomment-7453935734), [worker acknowledgement](https://github.com/kloudocean-kodex/commandos-control/issues/2#issuecomment-7453948209).
- **G3 authenticated result and private evidence passed for the synthetic ping.** The [signed result](https://github.com/kloudocean-kodex/commandos-control/issues/2#issuecomment-7453958460) verified against the reconstructed request and pinned Ed25519 public key. The original artifact was retrieved through the private ATLAS chat and independently matched the signed SHA-256 digest.
- **G2 relay replay checks pass offline.** The planner tests repeated comment snapshots, conflicts, sticky acknowledgements, and retries that preserve the original expiry and envelope bytes. Live concurrent receiver claims remain open.
- **G4 input and freshness checks pass offline.** The two worker comments from the live synthetic ping triggered skipped Actions jobs. Other live negative cases remain open. [Acknowledgement event run](https://github.com/kloudocean-kodex/commandos-control/actions/runs/47624810072) · [Result event run](https://github.com/kloudocean-kodex/commandos-control/actions/runs/47624883514)
- **G5 and G6 remain open.** They cover provider usage measurement and a signing-key rotation drill.

Run the offline suite with `python3 -m unittest discover -s .github/atlas -v`. A local OpenSSL executable with Ed25519 support is required for the result-verifier tests.
