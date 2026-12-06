#!/usr/bin/env python3
"""Plan ATLAS dispatches for every owner comment on an issue.

stdin is not used. Comments come from `gh api --paginate --slurp` plus, when
present, the workflow event file so the triggering comment cannot be missed.

A comment is dispatched only when GitHub says it was performed by the pinned
ChatGPT connector. A manual comment and a self-asserted origin field are not
proof. issued_at is the comment's created_at, so a rerun rebuilds the same
envelope. A receipt whose hash differs is a conflict and is not POSTed.

Relay receipts count only on comments performed by the GitHub Actions app.
Worker receipts count only on comments performed by the Cursor app as the owner.
Markers typed into a dispatch comment are ignored.
"""
import argparse
import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from extract_fence import extract_task
from validate_envelope import canonicalize

OWNER = "kloudocean-kodex"
REPO = "kloudocean-kodex/commandos-control"
CONNECTOR_SLUG = "chatgpt-codex-connector"
CONNECTOR_ID = 1144995
CONNECTOR_OWNER = "openai"
ACTIONS_SLUG = "github-actions"
ACTIONS_ID = 15368
CURSOR_SLUG = "cursor"
CURSOR_ID = 1210556
MAX_EMITTED = 100
STAMP = re.compile(r"^([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(?:\.[0-9]+)?Z$")
RELAY_MARK = re.compile(
    r"<!-- atlas-relay:(gha-\d+) sha=([0-9a-f]{64}) http=([0-9]{3}) "
    r"issued_at=(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z) -->"
)
REJECT_MARK = re.compile(r"<!-- atlas-relay-rejected:(\d+) -->")
HOLD_MARK = re.compile(r"<!-- atlas-relay-hold:(\d+) -->")
WORKER_MARK = re.compile(r"<!-- atlas-request:(gha-\d+) state=(accepted|done) -->")
ALLOWED_REASONS = {
    "first line must be exactly /atlas-dispatch",
    "expected exactly one ```json block",
    "json block too large",
    "not JSON",
    "comment must supply only schema, task_id, kind, params",
    "envelope too large",
    "not an object",
    "unexpected or missing top-level fields",
    "schema",
    "task_id",
    "request_id",
    "issued_at must be YYYY-MM-DDTHH:MM:SSZ",
    "issued_at outside freshness window",
    "kind nexus_attest is not enabled",
    "kind not allowlisted",
    "params",
    "ping takes no params",
    "status_report takes no params",
    "http_fetch params must be exactly {url}",
    "url host not allowlisted or not plain https",
    "reply_to",
    "origin",
    "not a connector dispatch",
    "edited comment",
    "conflicting envelope hash for request id",
    "conflicting snapshots for comment id",
    "invalid request",
}


def reject(msg: str) -> None:
    print("REJECT:", msg, file=sys.stderr)
    raise SystemExit(2)


def norm_stamp(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    match = STAMP.fullmatch(value)
    if not match:
        return None
    return match.group(1) + "Z"


def app_identity(comment: dict) -> tuple[str | None, int | None, str | None]:
    app = comment.get("performed_via_github_app")
    if not isinstance(app, dict):
        return None, None, None
    slug = app.get("slug") if isinstance(app.get("slug"), str) else None
    app_id = app.get("id")
    if type(app_id) is not int:
        app_id = None
    owner = app.get("owner")
    owner_login = owner.get("login") if isinstance(owner, dict) and isinstance(owner.get("login"), str) else None
    return slug, app_id, owner_login


def flatten(payload: object) -> list[dict]:
    if not isinstance(payload, list):
        reject("comments")
    if all(isinstance(page, list) for page in payload):
        return [item for page in payload for item in page if isinstance(item, dict)]
    return [item for item in payload if isinstance(item, dict)]


def merge_event(comments: list[dict], event: object) -> list[dict]:
    if not isinstance(event, dict):
        return comments
    comment = event.get("comment")
    if not isinstance(comment, dict) or type(comment.get("id")) is not int:
        return comments
    if any(c.get("id") == comment["id"] for c in comments):
        return comments
    return comments + [comment]


def collect_receipts(comments: list[dict]) -> dict[str, dict]:
    state: dict[str, dict] = {}
    for comment in comments:
        body = comment.get("body")
        if not isinstance(body, str):
            continue
        slug, app_id, app_owner = app_identity(comment)
        login = (comment.get("user") or {}).get("login") if isinstance(comment.get("user"), dict) else None
        if (slug, app_id, app_owner, login) == (ACTIONS_SLUG, ACTIONS_ID, "github", "github-actions[bot]"):
            for request_id, sha, http, issued in RELAY_MARK.findall(body):
                state.setdefault(request_id, {}).setdefault("relay", set()).add((sha, issued, http))
            for comment_id in REJECT_MARK.findall(body):
                state.setdefault("gha-" + comment_id, {})["rejected"] = True
            for comment_id in HOLD_MARK.findall(body):
                state.setdefault("gha-" + comment_id, {})["hold"] = True
        if slug == CURSOR_SLUG and app_id == CURSOR_ID and login == OWNER:
            for request_id, _status in WORKER_MARK.findall(body):
                state.setdefault(request_id, {})["worker"] = True
    return state


def candidate(comment: dict) -> bool:
    user = comment.get("user")
    login = user.get("login") if isinstance(user, dict) else None
    body = comment.get("body")
    if login != OWNER or comment.get("author_association") != "OWNER":
        return False
    if not isinstance(body, str) or not body.startswith("/atlas-dispatch"):
        return False
    slug, _app_id, _owner = app_identity(comment)
    return slug != CURSOR_SLUG


def build_envelope(
    comment: dict, repo: str, issue: int, *, historical: bool = False, now: datetime | None = None
) -> tuple[bytes | None, str | None, str | None, str]:
    """Return envelope bytes, sha, issued_at, and a reason when envelope is None."""
    slug, app_id, owner = app_identity(comment)
    if slug != CONNECTOR_SLUG or app_id != CONNECTOR_ID or owner != CONNECTOR_OWNER:
        return None, None, None, "not a connector dispatch"
    created = norm_stamp(comment.get("created_at"))
    updated = norm_stamp(comment.get("updated_at"))
    if created is None or updated is None:
        return None, None, None, "issued_at must be YYYY-MM-DDTHH:MM:SSZ"
    if comment["created_at"] != comment["updated_at"]:
        return None, None, None, "edited comment"
    # Historical verification reconstructs the original bytes without extending
    # the ten-minute delivery window. Dispatch planning uses the current clock.
    try:
        _, task = extract_task(comment["body"])
        stamped = {
            **task,
            "request_id": "gha-" + str(comment["id"]),
            "issued_at": created,
            "reply_to": {"repo": repo, "issue": issue},
            "origin": {"system": "chatgpt-dot", "actor": comment["user"]["login"]},
        }
        reference_time = datetime.fromisoformat(created.removesuffix("Z") + "+00:00") if historical else now
        canonical = canonicalize(json.dumps(stamped).encode("utf-8"), now=reference_time)
    except ValueError as exc:
        reason = str(exc)
        return None, None, None, reason if reason in ALLOWED_REASONS else "invalid request"
    digest = hashlib.sha256(canonical).hexdigest()
    return canonical, digest, created, ""


def plan(
    comments: list[dict], repo: str, issue: int, config_ok: bool, out_dir: Path,
    *, now: datetime | None = None,
) -> list[dict]:
    out_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    comments = [item for item in comments if type(item.get("id")) is int and item["id"] > 0]
    comments.sort(key=lambda item: item["id"])
    receipts = collect_receipts(comments)
    snapshots = {}
    conflicts = set()
    for comment in comments:
        if candidate(comment):
            comment_id = comment["id"]
            snapshot = (comment["body"], comment.get("created_at"), comment.get("updated_at"), app_identity(comment))
            previous, _ = snapshots.setdefault(comment_id, (snapshot, comment))
            if previous != snapshot:
                conflicts.add(comment_id)

    emitted: list[dict] = []
    for comment_id, (_, comment) in snapshots.items():
        request_id = f"gha-{comment_id}"
        prior = receipts.get(request_id, {})
        if prior.get("rejected") or prior.get("worker"):
            continue
        relay = prior.get("relay", ())
        accepted = any(status == "200" for _, _, status in relay)
        if comment_id in conflicts:
            envelope, digest, issued_at, reason = None, None, None, "conflicting snapshots for comment id"
        else:
            envelope, digest, issued_at, reason = build_envelope(comment, repo, issue, now=now)
        if envelope is None:
            if accepted:
                continue
            emitted.append({"comment_id": comment_id, "action": "reject", "request_id": request_id, "reason": reason})
        elif any((sha, issued) != (digest, issued_at) for sha, issued, _ in relay):
            emitted.append({
                "comment_id": comment_id,
                "action": "reject",
                "request_id": request_id,
                "reason": "conflicting envelope hash for request id",
            })
        elif accepted:
            continue
        elif any(status not in {"000", "408", "429"} and not status.startswith("5") for _, _, status in relay):
            continue
        elif not config_ok:
            if prior.get("hold"):
                continue
            emitted.append({
                "comment_id": comment_id,
                "action": "hold",
                "request_id": request_id,
                "sha": digest,
                "issued_at": issued_at,
            })
        else:
            name = f"envelope-{comment_id}.json"
            path = out_dir / name
            path.write_bytes(envelope)
            path.chmod(0o600)
            emitted.append({
                "comment_id": comment_id,
                "action": "post",
                "request_id": request_id,
                "sha": digest,
                "issued_at": issued_at,
                "envelope_file": name,
            })
        if len(emitted) >= MAX_EMITTED:
            break
    return emitted


def write_receipts(plan_dir: Path) -> list[str]:
    manifest = json.loads((plan_dir / "manifest.json").read_text(encoding="utf-8"))
    bodies = plan_dir / "comment-bodies"
    bodies.mkdir(mode=0o700, exist_ok=True)
    names: list[str] = []
    for item in manifest:
        comment_id = item["comment_id"]
        if type(comment_id) is not int:
            continue
        request_id = item["request_id"]
        if not re.fullmatch(r"gha-[1-9][0-9]{0,18}", request_id):
            continue
        action = item["action"]
        path = bodies / (str(comment_id) + ".md")
        if action == "reject":
            reason = item.get("reason")
            if reason not in ALLOWED_REASONS:
                reason = "invalid request"
            path.write_text(
                "### atlas-dispatch relay\n"
                f"- Comment: `{comment_id}`\n"
                f"- Result: **rejected before sending** ({reason})\n\n"
                "Nothing was sent to ATLAS.\n"
                f"<!-- atlas-relay-rejected:{comment_id} -->\n",
                encoding="utf-8",
            )
        elif action == "hold":
            path.write_text(
                "### atlas-dispatch relay\n"
                f"- Comment: `{comment_id}`\n"
                "- Result: **not sent** (webhook configuration rejected before send)\n\n"
                "Nothing was sent to ATLAS. Renewal is replacement of the environment secrets; "
                "issued_at is not rewritten on a later run.\n"
                f"<!-- atlas-relay-hold:{comment_id} -->\n",
                encoding="utf-8",
            )
        elif action == "post":
            status_path = plan_dir / (item["envelope_file"] + ".status")
            if not status_path.is_file():
                continue
            status = json.loads(status_path.read_text(encoding="utf-8"))
            if status.get("outcome") == "hold":
                path.write_text(
                    "### atlas-dispatch relay\n"
                    f"- Comment: `{comment_id}`\n"
                    "- Result: **not sent** (webhook configuration rejected before send)\n\n"
                    "Nothing was sent to ATLAS. Renewal is replacement of the environment secrets; "
                    "issued_at is not rewritten on a later run.\n"
                    f"<!-- atlas-relay-hold:{comment_id} -->\n",
                    encoding="utf-8",
                )
            elif status.get("outcome") == "posted":
                http = status.get("http")
                run = status.get("run") or ""
                sha = item.get("sha")
                issued_at = item.get("issued_at")
                if not re.fullmatch(r"[0-9]{3}", str(http)):
                    continue
                if run and not re.fullmatch(r"[0-9a-fA-F-]{36}", run):
                    continue
                if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
                    continue
                if not isinstance(issued_at, str) or norm_stamp(issued_at) != issued_at:
                    continue
                shown_run = run or "n/a"
                path.write_text(
                    "### atlas-dispatch relay\n"
                    f"- Request ID: `{request_id}`\n"
                    f"- Sender app: `{CONNECTOR_SLUG}`\n"
                    f"- Envelope sha256: `{sha}`\n"
                    f"- Issued at: `{issued_at}` (immutable comment created_at; a rerun does not renew it)\n"
                    f"- Webhook HTTP status: `{http}`\n"
                    f"- Routine run: `{shown_run}`\n\n"
                    "Relay only. The result arrives from ATLAS in a separate signed comment. "
                    "Verify it with `.github/atlas/verify_result.py` against this sha256 and request id. "
                    "A valid signature does not prove the human-readable summary or the private evidence bytes.\n"
                    f"<!-- atlas-relay:{request_id} sha={sha} http={http} issued_at={issued_at} -->\n",
                    encoding="utf-8",
                )
            else:
                continue
        else:
            continue
        names.append(path.name)
    (plan_dir / "receipt-names.txt").write_text("".join(name + "\n" for name in names), encoding="utf-8")
    return names


def mark_holds(plan_dir: Path) -> None:
    manifest = json.loads((plan_dir / "manifest.json").read_text(encoding="utf-8"))
    for item in manifest:
        if item.get("action") != "post":
            continue
        name = item["envelope_file"]
        if not re.fullmatch(r"envelope-[1-9][0-9]{0,18}\.json", name):
            continue
        (plan_dir / (name + ".status")).write_text('{"outcome":"hold"}\n', encoding="utf-8")


def load_inputs(comments_path: Path, event_path: Path | None) -> list[dict]:
    comments = flatten(json.loads(comments_path.read_text(encoding="utf-8")))
    if event_path is not None and event_path.is_file():
        comments = merge_event(comments, json.loads(event_path.read_text(encoding="utf-8")))
    return comments


def main() -> None:
    parser = argparse.ArgumentParser(description="Plan or render ATLAS dispatch receipts")
    parser.add_argument("--comments", type=Path)
    parser.add_argument("--event", type=Path)
    parser.add_argument("--repo")
    parser.add_argument("--issue", type=int)
    parser.add_argument("--config-ok", choices=("true", "false"))
    parser.add_argument("--out-dir", type=Path)
    parser.add_argument("--write-receipts", action="store_true")
    parser.add_argument("--mark-holds", action="store_true")
    parser.add_argument("--post-list", action="store_true")
    parser.add_argument("--plan-dir", type=Path)
    args = parser.parse_args()
    if args.write_receipts or args.mark_holds or args.post_list:
        if args.plan_dir is None:
            reject("invalid request")
        if args.mark_holds:
            mark_holds(args.plan_dir)
        if args.write_receipts:
            write_receipts(args.plan_dir)
        if args.post_list:
            manifest = json.loads((args.plan_dir / "manifest.json").read_text(encoding="utf-8"))
            for item in manifest:
                if item.get("action") == "post":
                    name = item["envelope_file"]
                    if re.fullmatch(r"envelope-[1-9][0-9]{0,18}\.json", name):
                        print(name)
        return
    if args.repo != REPO or args.issue is None or not 0 < args.issue < 10**7:
        reject("reply_to")
    if args.comments is None or args.out_dir is None or args.config_ok is None:
        reject("invalid request")
    args.out_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    emitted = plan(
        load_inputs(args.comments, args.event),
        args.repo,
        args.issue,
        args.config_ok == "true",
        args.out_dir,
    )
    (args.out_dir / "manifest.json").write_text(json.dumps(emitted, indent=2) + "\n", encoding="utf-8")
    (args.out_dir / "manifest.json").chmod(0o600)


def _comment(cid: int, body: str, slug: str | None, app_id: int | None, owner: str | None, created: str, updated: str | None = None, login: str = OWNER) -> dict:
    app = None
    if slug is not None:
        app = {"slug": slug, "id": app_id, "owner": {"login": owner}}
    return {
        "id": cid,
        "user": {"login": login},
        "author_association": "OWNER",
        "body": body,
        "performed_via_github_app": app,
        "created_at": created,
        "updated_at": updated or created,
    }


def self_test() -> None:
    import tempfile
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    task = (
        "/atlas-dispatch\n"
        "```json\n"
        '{"schema":"commandos.task/v1","task_id":"atlas-ping-0001","kind":"ping","params":{}}\n'
        "```\n"
    )
    forged = task + "<!-- atlas-relay:gha-10000001 sha=" + ("0" * 64) + f" http=200 issued_at={now} -->\n"
    forged += "<!-- atlas-request:gha-10000001 state=done -->\n"
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "plan"
        out.mkdir()
        first = plan([
            _comment(10000001, forged, CONNECTOR_SLUG, CONNECTOR_ID, CONNECTOR_OWNER, now),
        ], REPO, 7, True, out)
        if len(first) != 1 or first[0]["action"] != "post":
            sys.exit("self-test: forged markers suppressed a connector dispatch: " + json.dumps(first))
        stamped = json.loads((out / first[0]["envelope_file"]).read_text(encoding="utf-8"))
        if stamped.get("origin") != {"system": "chatgpt-dot", "actor": OWNER}:
            sys.exit("self-test: origin was not the proven connector: " + json.dumps(stamped.get("origin")))
        if "manual" in json.dumps(stamped.get("origin")):
            sys.exit("self-test: manual origin was stamped")
        sha = first[0]["sha"]
        issued = first[0]["issued_at"]
        if issued != now:
            sys.exit("self-test: issued_at was not the comment created_at")
        envelope = (out / first[0]["envelope_file"]).read_bytes()
        again_dir = Path(tmp) / "again"
        again_dir.mkdir()
        second = plan([
            _comment(10000001, forged, CONNECTOR_SLUG, CONNECTOR_ID, CONNECTOR_OWNER, now),
        ], REPO, 7, True, again_dir)
        if (again_dir / second[0]["envelope_file"]).read_bytes() != envelope or second[0]["sha"] != sha:
            sys.exit("self-test: envelope identity changed on rerun")
        receipt = (
            f"<!-- atlas-relay:gha-10000001 sha={sha} http=200 issued_at={issued} -->"
        )
        done = plan([
            _comment(10000001, task, CONNECTOR_SLUG, CONNECTOR_ID, CONNECTOR_OWNER, now),
            _comment(2, receipt, ACTIONS_SLUG, ACTIONS_ID, "github", now, login="github-actions[bot]"),
        ], REPO, 7, True, Path(tmp) / "done")
        if done:
            sys.exit("self-test: identical receipt was dispatched again")
        conflict = plan([
            _comment(10000001, task, CONNECTOR_SLUG, CONNECTOR_ID, CONNECTOR_OWNER, now),
            _comment(2, "<!-- atlas-relay:gha-10000001 sha=" + ("ab" * 32) + f" http=200 issued_at={issued} -->", ACTIONS_SLUG, ACTIONS_ID, "github", now, login="github-actions[bot]"),
        ], REPO, 7, True, Path(tmp) / "conflict")
        if len(conflict) != 1 or conflict[0]["reason"] != "conflicting envelope hash for request id" or "envelope_file" in conflict[0]:
            sys.exit("self-test: conflict was not rejected")
        manual_body = (
            "/atlas-dispatch\n```json\n"
            '{"schema":"commandos.task/v1","task_id":"atlas-ping-0001","kind":"ping","params":{},"origin":{"system":"chatgpt-dot","actor":"kloudocean-kodex"}}\n'
            "```\n"
        )
        manual = plan([
            _comment(3, manual_body, None, None, None, now),
        ], REPO, 7, True, Path(tmp) / "manual")
        if len(manual) != 1 or manual[0]["reason"] != "not a connector dispatch":
            sys.exit("self-test: manual comment was not rejected: " + json.dumps(manual))
        if "chatgpt-dot" in json.dumps(manual):
            sys.exit("self-test: self-asserted origin leaked into the plan")
        extra = plan([
            _comment(4, manual_body, CONNECTOR_SLUG, CONNECTOR_ID, CONNECTOR_OWNER, now),
        ], REPO, 7, True, Path(tmp) / "extra")
        if extra[0]["reason"] != "comment must supply only schema, task_id, kind, params":
            sys.exit("self-test: extra origin field was accepted: " + json.dumps(extra))
        worker = plan([
            _comment(10000001, task, CONNECTOR_SLUG, CONNECTOR_ID, CONNECTOR_OWNER, now),
            _comment(5, "<!-- atlas-request:gha-10000001 state=done -->", CURSOR_SLUG, CURSOR_ID, "cursor", now),
        ], REPO, 7, True, Path(tmp) / "worker")
        if worker:
            sys.exit("self-test: worker receipt did not suppress dispatch")
        edited = plan([
            _comment(6, task, CONNECTOR_SLUG, CONNECTOR_ID, CONNECTOR_OWNER, now, "2026-12-06T08:00:00Z"),
        ], REPO, 7, True, Path(tmp) / "edited")
        if edited[0]["reason"] != "edited comment":
            sys.exit("self-test: edited comment was accepted")
        stale = plan([
            _comment(10000008, task, CONNECTOR_SLUG, CONNECTOR_ID, CONNECTOR_OWNER, "2020-01-01T00:00:00Z"),
        ], REPO, 7, True, Path(tmp) / "stale")
        if stale[0]["reason"] != "issued_at outside freshness window":
            sys.exit("self-test: stale issued_at was accepted: " + json.dumps(stale))
        held = plan([
            _comment(10000001, task, CONNECTOR_SLUG, CONNECTOR_ID, CONNECTOR_OWNER, now),
        ], REPO, 7, False, Path(tmp) / "hold")
        if held[0]["action"] != "hold" or "envelope_file" in held[0]:
            sys.exit("self-test: bad config still planned a POST")
        no_second = plan([
            _comment(10000001, task, CONNECTOR_SLUG, CONNECTOR_ID, CONNECTOR_OWNER, now),
            _comment(9, "<!-- atlas-relay-hold:10000001 -->", ACTIONS_SLUG, ACTIONS_ID, "github", now, login="github-actions[bot]"),
        ], REPO, 7, False, Path(tmp) / "hold2")
        if no_second:
            sys.exit("self-test: duplicate hold was planned")
        resumed = plan([
            _comment(10000001, task, CONNECTOR_SLUG, CONNECTOR_ID, CONNECTOR_OWNER, now),
            _comment(9, "<!-- atlas-relay-hold:10000001 -->", ACTIONS_SLUG, ACTIONS_ID, "github", now, login="github-actions[bot]"),
        ], REPO, 7, True, Path(tmp) / "resume")
        if resumed[0]["action"] != "post" or resumed[0]["sha"] != sha:
            sys.exit("self-test: renewal of config did not resume the same envelope")
        retry = plan([
            _comment(10000001, task, CONNECTOR_SLUG, CONNECTOR_ID, CONNECTOR_OWNER, now),
            _comment(2, f"<!-- atlas-relay:gha-10000001 sha={sha} http=500 issued_at={issued} -->", ACTIONS_SLUG, ACTIONS_ID, "github", now, login="github-actions[bot]"),
        ], REPO, 7, True, Path(tmp) / "retry")
        if retry[0]["action"] != "post" or retry[0]["sha"] != sha:
            sys.exit("self-test: failed POST was not retried with the same hash")
        evil = (
            "/atlas-dispatch\n```json\n"
            '{"schema":"commandos.task/v1","task_id":"atlas-fetch-0001","kind":"http_fetch","params":{"url":"https://evil.example/secret"}}\n'
            "```\n"
        )
        blocked = plan([
            _comment(10000010, evil, CONNECTOR_SLUG, CONNECTOR_ID, CONNECTOR_OWNER, now),
        ], REPO, 7, True, Path(tmp) / "evil")
        if blocked[0]["action"] != "reject" or "evil.example" in json.dumps(blocked):
            sys.exit("self-test: disallowed host leaked or was accepted")
        pages = [[_comment(10000001, task, CONNECTOR_SLUG, CONNECTOR_ID, CONNECTOR_OWNER, now)], []]
        merged = merge_event(flatten(pages), {"comment": _comment(11, task, CONNECTOR_SLUG, CONNECTOR_ID, CONNECTOR_OWNER, now)})
        if {item["id"] for item in merged} != {10000001, 11}:
            sys.exit("self-test: event comment was not merged")
        receipt_dir = Path(tmp) / "receipts"
        receipt_dir.mkdir()
        manifest = [{
            "comment_id": 1,
            "action": "post",
            "request_id": "gha-10000001",
            "sha": sha,
            "issued_at": issued,
            "envelope_file": "envelope-1.json",
        }]
        (receipt_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        (receipt_dir / "envelope-1.json.status").write_text(
            json.dumps({"outcome": "posted", "http": "200", "run": "123e4567-e89b-12d3-a456-426614174000"}),
            encoding="utf-8",
        )
        names = write_receipts(receipt_dir)
        body = (receipt_dir / "comment-bodies" / names[0]).read_text(encoding="utf-8")
        if f"<!-- atlas-relay:gha-10000001 sha={sha} http=200 issued_at={issued} -->" not in body:
            sys.exit("self-test: receipt marker missing")
        if "synthetic" in body or "ATLAS_WEBHOOK" in body:
            sys.exit("self-test: receipt leaked unexpected material")
        if "does not prove the human-readable summary or the private evidence bytes" not in body:
            sys.exit("self-test: receipt does not record the evidence limit")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        self_test()
    else:
        main()
