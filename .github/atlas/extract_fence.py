#!/usr/bin/env python3
"""Read an issue-comment body on stdin; print the single ```json fenced block that follows the
first line, which must be exactly '/atlas-dispatch'. Fail closed (exit 2, message on stderr).

The commenter may supply only schema, task_id, kind, and params. Any other field, including a
self-asserted origin, request_id, issued_at, or reply_to, is rejected rather than ignored.
"""
import re
import sys

from validate_envelope import ValidationError, strict_json

MAX_FENCE_BYTES = 8192
COMMENT_FIELDS = {"schema", "task_id", "kind", "params"}


def extract_task(text: str) -> tuple[str, dict]:
    text = text.replace("\r\n", "\n")
    first, _, rest = text.partition("\n")
    if first != "/atlas-dispatch":
        raise ValidationError("first line must be exactly /atlas-dispatch")
    fences = re.findall(r"^```json[ \t]*\n(.*?)\n```[ \t]*$", rest, re.S | re.M)
    if len(fences) != 1:
        raise ValidationError("expected exactly one ```json block")
    if len(fences[0].encode()) > MAX_FENCE_BYTES:
        raise ValidationError("json block too large")
    obj = strict_json(fences[0])
    if not isinstance(obj, dict) or set(obj) != COMMENT_FIELDS:
        raise ValidationError("comment must supply only schema, task_id, kind, params")
    return fences[0], obj


def main() -> None:
    try:
        block, _ = extract_task(sys.stdin.buffer.read().decode("utf-8"))
    except UnicodeDecodeError:
        print("REJECT: not JSON", file=sys.stderr)
        raise SystemExit(2) from None
    except ValidationError as exc:
        print("REJECT:", exc, file=sys.stderr)
        raise SystemExit(2) from None
    sys.stdout.buffer.write(block.encode("utf-8"))


if __name__ == "__main__":
    main()
