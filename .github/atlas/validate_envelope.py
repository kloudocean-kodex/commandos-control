#!/usr/bin/env python3
"""Validate a commandos.task/v1 envelope (stdlib only, fail closed).

stdin: envelope JSON.  stdout: canonical JSON (sorted keys, compact, UTF-8, NO trailing newline).
exit 2 + one-line reason on stderr when rejected. The reason strings are fixed text only.
Allowlists live here (and in the ATLAS receiver), never in the payload."""
import json
import re
import sys
from datetime import datetime, timedelta, timezone

SCHEMA = "commandos.task/v1"
MAX_BYTES = 16 * 1024
FRESHNESS = timedelta(minutes=10)
ALLOWED_REPOS = {"kloudocean-kodex/commandos-control"}
ENABLED_KINDS = ("ping", "http_fetch", "status_report")   # nexus_attest is reserved, NOT enabled
FETCH_HOSTS = {"example.com", "www.example.com"}
ID_RE = re.compile(r"^[A-Za-z0-9._:-]{8,128}$")
TASK_RE = re.compile(r"^[a-z0-9][a-z0-9-]{3,63}$")
FIELDS = {"schema", "task_id", "request_id", "issued_at", "kind", "params", "reply_to", "origin"}
SYSTEMS = {"chatgpt-dot", "github-actions", "nexus", "manual"}


class ValidationError(ValueError):
    pass


def fail(msg: str) -> None:
    raise ValidationError(msg)


def check_params(kind: str, p: dict) -> None:
    if kind in ("ping", "status_report"):
        if p != {}:
            fail(kind + " takes no params")
    elif kind == "http_fetch":
        if set(p) != {"url"} or not isinstance(p["url"], str):
            fail("http_fetch params must be exactly {url}")
        m = re.match(r"^https://([a-z0-9.-]+)(/[A-Za-z0-9._~/%-]*)?$", p["url"])
        if not m or m.group(1) not in FETCH_HOSTS:
            fail("url host not allowlisted or not plain https")


def canonicalize(raw: bytes, *, now: datetime | None = None) -> bytes:
    if len(raw) > MAX_BYTES:
        fail("envelope too large")
    try:
        d = json.loads(raw)
    except ValueError:
        fail("not JSON")
    if not isinstance(d, dict):
        fail("not an object")
    if set(d) != FIELDS:
        fail("unexpected or missing top-level fields")
    if d["schema"] != SCHEMA:
        fail("schema")
    if not (isinstance(d["task_id"], str) and TASK_RE.match(d["task_id"])):
        fail("task_id")
    if not (isinstance(d["request_id"], str) and ID_RE.match(d["request_id"])):
        fail("request_id")
    try:
        t = datetime.strptime(d["issued_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (ValueError, TypeError):
        fail("issued_at must be YYYY-MM-DDTHH:MM:SSZ")
    if abs((now or datetime.now(timezone.utc)) - t) > FRESHNESS:
        fail("issued_at outside freshness window")
    if d["kind"] == "nexus_attest":
        fail("kind nexus_attest is not enabled")
    if d["kind"] not in ENABLED_KINDS:
        fail("kind not allowlisted")
    if not isinstance(d["params"], dict):
        fail("params")
    check_params(d["kind"], d["params"])
    r = d["reply_to"]
    if not (isinstance(r, dict) and set(r) == {"repo", "issue"} and r["repo"] in ALLOWED_REPOS
            and isinstance(r["issue"], int) and not isinstance(r["issue"], bool) and 0 < r["issue"] < 10**7):
        fail("reply_to")
    o = d["origin"]
    if not (isinstance(o, dict) and set(o) == {"system", "actor"} and o["system"] in SYSTEMS
            and isinstance(o["actor"], str) and re.match(r"^[A-Za-z0-9._@:-]{1,64}$", o["actor"])):
        fail("origin")
    return json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def main() -> None:
    try:
        canonical = canonicalize(sys.stdin.buffer.read())
    except ValidationError as exc:
        print("REJECT:", exc, file=sys.stderr)
        sys.exit(2)
    sys.stdout.buffer.write(canonical)


if __name__ == "__main__":
    main()
