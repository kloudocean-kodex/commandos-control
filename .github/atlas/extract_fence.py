#!/usr/bin/env python3
"""Read an issue-comment body on stdin; print the single ```json fenced block that follows the
first line, which must be exactly '/atlas-dispatch'. Fail closed (exit 2, message on stderr).

The commenter may supply only schema, task_id, kind, and params. Any other field, including a
self-asserted origin, request_id, issued_at, or reply_to, is rejected rather than ignored.
"""
import json
import re
import sys

MAX_FENCE_BYTES = 8192
COMMENT_FIELDS = {"schema", "task_id", "kind", "params"}


def reject(msg: str) -> None:
    print("REJECT:", msg, file=sys.stderr)
    raise SystemExit(2)


def main() -> None:
    text = sys.stdin.read().replace("\r\n", "\n")
    first, _, rest = text.partition("\n")
    if first.strip() != "/atlas-dispatch":
        reject("first line must be exactly /atlas-dispatch")
    fences = re.findall(r"^```json[ \t]*\n(.*?)\n```[ \t]*$", rest, re.S | re.M)
    if len(fences) != 1:
        reject("expected exactly one ```json block")
    if len(fences[0].encode()) > MAX_FENCE_BYTES:
        reject("json block too large")
    try:
        obj = json.loads(fences[0])
    except ValueError:
        reject("not JSON")
    if not isinstance(obj, dict) or set(obj) != COMMENT_FIELDS:
        reject("comment must supply only schema, task_id, kind, params")
    sys.stdout.write(fences[0])


if __name__ == "__main__":
    main()
