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
ACTOR_RE = re.compile(r"^[A-Za-z0-9._@:-]{1,64}$")
STAMP_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
FIELDS = {"schema", "task_id", "request_id", "issued_at", "kind", "params", "reply_to", "origin"}
SYSTEMS = {"chatgpt-dot", "github-actions", "nexus", "manual"}


class ValidationError(ValueError):
    pass


def unique_object(items: list[tuple[str, object]]) -> dict:
    obj = {}
    for name, value in items:
        if name in obj:
            raise ValidationError("not JSON")
        obj[name] = value
    return obj


def reject_constant(_value: str) -> None:
    raise ValidationError("not JSON")


def strict_json(text: str) -> object:
    try:
        return json.loads(text, object_pairs_hook=unique_object, parse_constant=reject_constant)
    except (ValueError, RecursionError):
        raise ValidationError("not JSON") from None


def check_params(kind: str, p: dict) -> None:
    if kind in ("ping", "status_report"):
        if p != {}:
            raise ValidationError(kind + " takes no params")
    elif kind == "http_fetch":
        if set(p) != {"url"} or not isinstance(p["url"], str):
            raise ValidationError("http_fetch params must be exactly {url}")
        m = re.fullmatch(r"https://([a-z0-9.-]+)(/[A-Za-z0-9._~/%-]*)?", p["url"])
        if not m or m.group(1) not in FETCH_HOSTS:
            raise ValidationError("url host not allowlisted or not plain https")


def canonicalize(raw: bytes, *, now: datetime | None = None) -> bytes:
    if len(raw) > MAX_BYTES:
        raise ValidationError("envelope too large")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise ValidationError("not JSON") from None
    d = strict_json(text)
    if not isinstance(d, dict):
        raise ValidationError("not an object")
    if set(d) != FIELDS:
        raise ValidationError("unexpected or missing top-level fields")
    if d["schema"] != SCHEMA:
        raise ValidationError("schema")
    if not (isinstance(d["task_id"], str) and TASK_RE.fullmatch(d["task_id"])):
        raise ValidationError("task_id")
    if not (isinstance(d["request_id"], str) and ID_RE.fullmatch(d["request_id"])):
        raise ValidationError("request_id")
    issued = d["issued_at"]
    if not (isinstance(issued, str) and STAMP_RE.fullmatch(issued)):
        raise ValidationError("issued_at must be YYYY-MM-DDTHH:MM:SSZ")
    try:
        t = datetime.strptime(issued, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        raise ValidationError("issued_at must be YYYY-MM-DDTHH:MM:SSZ") from None
    if abs((now or datetime.now(timezone.utc)) - t) > FRESHNESS:
        raise ValidationError("issued_at outside freshness window")
    if d["kind"] == "nexus_attest":
        raise ValidationError("kind nexus_attest is not enabled")
    if d["kind"] not in ENABLED_KINDS:
        raise ValidationError("kind not allowlisted")
    if not isinstance(d["params"], dict):
        raise ValidationError("params")
    check_params(d["kind"], d["params"])
    r = d["reply_to"]
    if not (isinstance(r, dict) and set(r) == {"repo", "issue"}
            and isinstance(r["repo"], str) and r["repo"] in ALLOWED_REPOS
            and type(r["issue"]) is int and 0 < r["issue"] < 10**7):
        raise ValidationError("reply_to")
    o = d["origin"]
    if not (isinstance(o, dict) and set(o) == {"system", "actor"}
            and isinstance(o["system"], str) and o["system"] in SYSTEMS
            and isinstance(o["actor"], str) and ACTOR_RE.fullmatch(o["actor"])):
        raise ValidationError("origin")
    return json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def main() -> None:
    try:
        canonical = canonicalize(sys.stdin.buffer.read(MAX_BYTES + 1))
    except ValidationError as exc:
        print("REJECT:", exc, file=sys.stderr)
        sys.exit(2)
    sys.stdout.buffer.write(canonical)


if __name__ == "__main__":
    main()
