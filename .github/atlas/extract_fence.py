#!/usr/bin/env python3
"""Read an issue-comment body on stdin; print the single ```json fenced block that follows the
first line, which must be exactly '/atlas-dispatch'. Fail closed (exit 2, message on stderr)."""
import re
import sys

MAX_FENCE_BYTES = 8192

def main() -> None:
    text = sys.stdin.read().replace("\r\n", "\n")
    first, _, rest = text.partition("\n")
    if first.strip() != "/atlas-dispatch":
        sys.exit("REJECT: first line must be exactly /atlas-dispatch")
    fences = re.findall(r"^```json[ \t]*\n(.*?)\n```[ \t]*$", rest, re.S | re.M)
    if len(fences) != 1:
        sys.exit("REJECT: expected exactly one ```json block")
    if len(fences[0].encode()) > MAX_FENCE_BYTES:
        sys.exit("REJECT: json block too large")
    sys.stdout.write(fences[0])

if __name__ == "__main__":
    main()
