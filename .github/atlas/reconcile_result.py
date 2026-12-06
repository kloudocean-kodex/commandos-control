#!/usr/bin/env python3
"""Reconcile one synthetic ATLAS request from raw GitHub issue comment pages."""

import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

from plan_reconcile import (
    ACTIONS_ID,
    ACTIONS_SLUG,
    CURSOR_ID,
    CURSOR_SLUG,
    OWNER,
    RELAY_MARK,
    REPO,
    WORKER_MARK,
    app_identity,
    build_envelope,
    candidate,
    flatten,
)
from verify_result import verify


def reconcile(
    comments: list[dict], issue: int, dispatch_id: int, *, private_evidence: Path | None = None
) -> dict:
    issue_url = f"https://api.github.com/repos/{REPO}/issues/{issue}"
    comments = [
        c for c in comments
        if c.get("issue_url") == issue_url
        and isinstance(c.get("body"), str)
        and type(c.get("id")) is int
    ]
    dispatches = [c for c in comments if c["id"] == dispatch_id and candidate(c)]
    if len(dispatches) != 1:
        raise ValueError("expected one original dispatch on the selected issue")
    envelope, digest, issued, reason = build_envelope(dispatches[0], REPO, issue, historical=True)
    if envelope is None:
        raise ValueError(reason)

    request_id = f"gha-{dispatch_id}"
    relay = []
    worker = {"accepted": [], "done": []}
    for comment in comments:
        slug, app_id, app_owner = app_identity(comment)
        author = (comment.get("user") or {}).get("login")
        if (slug, app_id, app_owner, author) == (ACTIONS_SLUG, ACTIONS_ID, "github", "github-actions[bot]"):
            for marker_id, marker_digest, status, marker_issued in RELAY_MARK.findall(comment["body"]):
                if marker_id != request_id:
                    continue
                if (marker_digest, marker_issued) != (digest, issued):
                    raise ValueError("relay receipt disagrees with reconstructed envelope")
                relay.append({"comment_id": comment["id"], "http_status": int(status)})
        if (slug, app_id, author) == (CURSOR_SLUG, CURSOR_ID, OWNER):
            for marker_id, state in WORKER_MARK.findall(comment["body"]):
                if marker_id == request_id:
                    worker[state].append(comment)

    state = {
        "issue": issue,
        "request_id": request_id,
        "issued_at": issued,
        "envelope_sha256": digest,
        "transport_accepted": any(receipt["http_status"] == 200 for receipt in relay),
        "relay_receipts": relay,
        "acknowledgement_comment_id": None,
        "result_comment_id": None,
        "signed_statement": None,
        "private_evidence_verified": False,
    }
    if len(worker["accepted"]) > 1 or len(worker["done"]) > 1:
        raise ValueError("duplicate ATLAS acknowledgement or result markers")
    if worker["accepted"]:
        state["acknowledgement_comment_id"] = worker["accepted"][0]["id"]
    if worker["done"]:
        result = worker["done"][0]
        if not state["transport_accepted"]:
            raise ValueError("missing authenticated HTTP 200 relay receipt")
        if not worker["accepted"] or worker["accepted"][0]["id"] >= result["id"]:
            raise ValueError("missing earlier ATLAS acknowledgement")
        signed = verify(result["body"], envelope, request_id)
        task = json.loads(envelope)
        if any(signed[key] != task[key] for key in ("task_id", "kind")):
            raise ValueError("signed task ID or kind disagrees with the dispatch")
        finished = datetime.strptime(signed["finished_at"], "%Y-%m-%dT%H:%M:%SZ")
        submitted = datetime.strptime(issued, "%Y-%m-%dT%H:%M:%SZ")
        if finished < submitted:
            raise ValueError("signed completion predates the dispatch")
        state["result_comment_id"] = result["id"]
        state["signed_statement"] = signed
    if private_evidence is not None:
        signed = state["signed_statement"]
        if signed is None:
            raise ValueError("private evidence requires a verified signed result")
        with private_evidence.open("rb") as artifact:
            actual_digest = hashlib.file_digest(artifact, "sha256").hexdigest()
        if actual_digest != signed["evidence_sha256"]:
            raise ValueError("private evidence SHA-256 disagrees with the signed result")
        state["private_evidence_verified"] = True
    return state


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--issue", type=int, required=True)
    parser.add_argument("--dispatch-comment-id", type=int, required=True)
    parser.add_argument("--comments", type=Path, required=True, help="Raw GitHub REST comment pages")
    parser.add_argument("--private-evidence", type=Path, help="Original evidence file retrieved privately")
    args = parser.parse_args()
    try:
        comments = flatten(json.loads(args.comments.read_text(encoding="utf-8-sig")))
        result = reconcile(comments, args.issue, args.dispatch_comment_id, private_evidence=args.private_evidence)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"REJECT: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
