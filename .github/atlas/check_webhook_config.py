#!/usr/bin/env python3
"""Fail closed unless ATLAS_WEBHOOK_URL and ATLAS_WEBHOOK_KEY are shaped for a safe POST.

Reads the two environment variables. Prints nothing on success. On failure prints one fixed
reason on stderr and exits 2. Never prints the URL, the key, or any part of either value.
This check has no expiry input: GitHub environment secrets do not expose one. Renewal is the
owner replacing those secrets; the next run observes the new values and does not record the old.
"""
import os
import re
import sys

URL_RE = re.compile(
    r"^https://[A-Za-z0-9.-]{1,253}(?::[0-9]{1,5})?(?:/[A-Za-z0-9._~%!$&*+=,;/-]{0,2000})?$"
)
KEY_RE = re.compile(r"^[A-Za-z0-9._~+/=-]{16,512}$")


def reject() -> None:
    print("REJECT: webhook configuration", file=sys.stderr)
    raise SystemExit(2)


def check(url: str, key: str) -> None:
    if not isinstance(url, str) or not isinstance(key, str):
        reject()
    if any(ch in url for ch in "\r\n\t \"'\\@?#"):
        reject()
    match = URL_RE.fullmatch(url)
    if not match:
        reject()
    port = re.search(r":([0-9]{1,5})(?:/|$)", url[8:])
    if port is not None and not 1 <= int(port.group(1)) <= 65535:
        reject()
    if not KEY_RE.fullmatch(key):
        reject()


def main() -> None:
    check(os.environ.get("ATLAS_WEBHOOK_URL", ""), os.environ.get("ATLAS_WEBHOOK_KEY", ""))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        marker = "unique-host-marker-not-a-secret"
        bad_url = "https://user:secret@" + marker + "/hook"
        try:
            check(bad_url, "synthetic-webhook-key-0001")
        except SystemExit as exc:
            if exc.code != 2:
                raise
        else:
            sys.exit("self-test: bad url was accepted")
        captured = []

        def fake_reject() -> None:
            captured.append("REJECT: webhook configuration")
            raise SystemExit(2)

        # Re-run the public failure path and prove the marker never appears.
        import io
        from contextlib import redirect_stderr

        buf = io.StringIO()
        with redirect_stderr(buf):
            try:
                check("http://" + marker + "/hook", "synthetic-webhook-key-0001")
            except SystemExit:
                pass
            try:
                check("https://" + marker + "/hook", "bad key\nwith-newline")
            except SystemExit:
                pass
            try:
                check("https://" + marker + "/hook?token=secret", "synthetic-webhook-key-0001")
            except SystemExit:
                pass
            check("https://" + marker + "/hook", "synthetic-webhook-key-0001")
        if marker in buf.getvalue() or "synthetic-webhook-key" in buf.getvalue():
            sys.exit("self-test: configuration value leaked")
        if buf.getvalue().count("REJECT: webhook configuration") != 3:
            sys.exit("self-test: expected three fixed rejections, got " + repr(buf.getvalue()))
        sys.exit(0)
    main()
