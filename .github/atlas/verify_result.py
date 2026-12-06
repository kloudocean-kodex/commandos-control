#!/usr/bin/env python3
"""Verify a commandos.result/v1 comment against the pinned ATLAS public key.

Exit 0 only when all of these hold:
  - exactly one atlas-result marker
  - the statement is canonical JSON with the exact field set
  - key_id is the pinned key
  - request_id equals the expected request id
  - envelope_sha256 equals the SHA-256 of the exact canonical envelope bytes
  - the Ed25519 signature over those statement bytes verifies

The signature covers only that statement. It does not cover the human-readable
summary. evidence_sha256 is a digest inside the statement; the signature does
not prove the private evidence bytes. Success still prints those two limits.
"""
import argparse
import base64
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

KEY_ID = "atlas-ed25519-7f3340af6d20c63b"
PUBLIC_KEY_PEM = """-----BEGIN PUBLIC KEY-----
MCowBQYDK2VwAyEA3OwhUIAWiDrQk2lMsZbIXlaqKxg1dPBkAu1ak5K7Vlg=
-----END PUBLIC KEY-----
"""
STATEMENT_FIELDS = {
    "envelope_sha256",
    "evidence_sha256",
    "finished_at",
    "key_id",
    "kind",
    "request_id",
    "schema",
    "status",
    "task_id",
}
KINDS = {"ping", "http_fetch", "status_report"}
HEX64 = re.compile(r"^[0-9a-f]{64}$")
STAMP = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$")
REQUEST_ID = re.compile(r"^[A-Za-z0-9._:-]{8,128}$")
TASK_ID = re.compile(r"^[a-z0-9][a-z0-9-]{3,63}$")
PRINTABLE = re.compile(r"^[\x20-\x7E]*$")


def reject(msg: str) -> None:
    print("REJECT:", msg, file=sys.stderr)
    raise SystemExit(2)


def extract_marker(comment: str) -> tuple[str, str]:
    text = comment.replace("\r\n", "\n")
    start = "<!-- atlas-result:"
    sep = " sig="
    end = " -->"
    found = []
    cursor = 0
    while True:
        at = text.find(start, cursor)
        if at < 0:
            break
        sig_at = text.find(sep, at + len(start))
        end_at = text.find(end, sig_at + len(sep)) if sig_at >= 0 else -1
        if sig_at < 0 or end_at < 0:
            reject("malformed result marker")
        found.append((text[at + len(start):sig_at], text[sig_at + len(sep):end_at]))
        cursor = end_at + len(end)
    if len(found) != 1:
        reject("expected exactly one result marker")
    statement, sig = found[0]
    if not statement.startswith("{") or not statement.endswith("}"):
        reject("statement")
    if not re.fullmatch(r"[A-Za-z0-9+/]{86}==", sig):
        reject("signature")
    return statement, sig


def check_statement(statement: str, expected_request_id: str) -> dict:
    try:
        data = json.loads(statement)
    except ValueError:
        reject("statement is not JSON")
    if not isinstance(data, dict) or set(data) != STATEMENT_FIELDS:
        reject("unexpected or missing statement fields")
    again = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    if again != statement:
        reject("statement is not canonical")
    for value in data.values():
        if not isinstance(value, str) or not PRINTABLE.fullmatch(value):
            reject("statement values must be printable ASCII strings")
    if data["schema"] != "commandos.result/v1":
        reject("schema")
    if data["key_id"] != KEY_ID:
        reject("key_id")
    if data["status"] not in {"ok", "failed"}:
        reject("status")
    if data["kind"] not in KINDS:
        reject("kind")
    if not HEX64.fullmatch(data["envelope_sha256"]) or not HEX64.fullmatch(data["evidence_sha256"]):
        reject("digest")
    if not STAMP.fullmatch(data["finished_at"]):
        reject("finished_at")
    if not REQUEST_ID.fullmatch(data["request_id"]) or not TASK_ID.fullmatch(data["task_id"]):
        reject("id")
    if data["request_id"] != expected_request_id:
        reject("request_id does not match expected request")
    return data


def verify_signature(statement: str, sig_b64: str, public_pem: str) -> None:
    try:
        sig = base64.b64decode(sig_b64, validate=True)
    except ValueError:
        reject("signature")
    if len(sig) != 64:
        reject("signature")
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        pub = directory / "pub.pem"
        stmt = directory / "statement.txt"
        sigf = directory / "sig.bin"
        pub.write_text(public_pem, encoding="ascii")
        stmt.write_bytes(statement.encode("utf-8"))
        sigf.write_bytes(sig)
        result = subprocess.run(
            [
                "openssl", "pkeyutl", "-verify", "-pubin", "-inkey", str(pub),
                "-rawin", "-in", str(stmt), "-sigfile", str(sigf),
            ],
            check=False,
            capture_output=True,
        )
    if result.returncode != 0:
        reject("signature did not verify")


def envelope_sha256(envelope: bytes) -> str:
    if envelope.endswith(b"\n"):
        reject("envelope has a trailing newline")
    return hashlib.sha256(envelope).hexdigest()


def verify(comment: str, envelope: bytes, expected_request_id: str, public_pem: str = PUBLIC_KEY_PEM) -> dict:
    statement, sig = extract_marker(comment)
    data = check_statement(statement, expected_request_id)
    digest = envelope_sha256(envelope)
    if data["envelope_sha256"] != digest:
        reject("envelope_sha256 does not match the canonical envelope")
    verify_signature(statement, sig, public_pem)
    return data


def report(data: dict) -> None:
    print(
        "VERIFIED signature key_id={key_id} request_id={request_id} envelope_sha256={envelope_sha256}".format(
            **data
        )
    )
    print("NOT_VERIFIED human_readable_summary")
    print("NOT_VERIFIED evidence_bytes digest_only=" + data["evidence_sha256"])


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify an ATLAS result comment")
    parser.add_argument("--comment", required=True, type=Path)
    parser.add_argument("--envelope", required=True, type=Path)
    parser.add_argument("--request-id", required=True)
    args = parser.parse_args()
    data = verify(
        args.comment.read_text(encoding="utf-8"),
        args.envelope.read_bytes(),
        args.request_id,
    )
    report(data)


def _sign(private_pem: str, statement: str) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        key = directory / "key.pem"
        stmt = directory / "statement.txt"
        sig = directory / "sig.bin"
        key.write_text(private_pem, encoding="ascii")
        stmt.write_bytes(statement.encode("utf-8"))
        subprocess.run(
            ["openssl", "pkeyutl", "-sign", "-inkey", str(key), "-rawin", "-in", str(stmt), "-out", str(sig)],
            check=True,
            capture_output=True,
        )
        return base64.b64encode(sig.read_bytes()).decode("ascii")


def self_test() -> None:
    generated = subprocess.run(
        ["openssl", "genpkey", "-algorithm", "ED25519"],
        check=True,
        capture_output=True,
        text=True,
    )
    private_pem = generated.stdout
    public = subprocess.run(
        ["openssl", "pkey", "-pubout"],
        input=private_pem,
        check=True,
        capture_output=True,
        text=True,
    )
    public_pem = public.stdout
    envelope = b'{"schema":"commandos.task/v1","task_id":"atlas-ping-0001"}'
    statement = json.dumps(
        {
            "envelope_sha256": hashlib.sha256(envelope).hexdigest(),
            "evidence_sha256": "ab" * 32,
            "finished_at": "2026-12-06T07:20:00Z",
            "key_id": KEY_ID,
            "kind": "ping",
            "request_id": "gha-10000001",
            "schema": "commandos.result/v1",
            "status": "ok",
            "task_id": "atlas-ping-0001",
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    sig = _sign(private_pem, statement)
    comment = (
        "### Grok Bot — ATLAS result\n"
        "Human summary that is not signed and must not become verified.\n"
        "<!-- atlas-request:gha-10000001 state=done -->\n"
        f"<!-- atlas-result:{statement} sig={sig} -->\n"
    )
    data = verify(comment, envelope, "gha-10000001", public_pem)
    if data["request_id"] != "gha-10000001":
        reject("self-test request")
    # A valid signature still does not verify the prose or the evidence bytes.
    rewritten = comment.replace("Human summary that is not signed", "Different unsigned prose")
    verify(rewritten, envelope, "gha-10000001", public_pem)
    try:
        verify(comment, b'{"different":true}', "gha-10000001", public_pem)
    except SystemExit as exc:
        if exc.code != 2:
            raise
    else:
        sys.exit("self-test: mismatched envelope was accepted")
    try:
        verify(comment, envelope, "gha-10000002", public_pem)
    except SystemExit as exc:
        if exc.code != 2:
            raise
    else:
        sys.exit("self-test: wrong request id was accepted")
    try:
        verify(comment, envelope, "gha-10000001", PUBLIC_KEY_PEM)
    except SystemExit as exc:
        if exc.code != 2:
            raise
    else:
        sys.exit("self-test: pinned key accepted a different key")
    pinned_der = base64.b64decode(PUBLIC_KEY_PEM.splitlines()[1])
    prefix = hashlib.sha256(pinned_der[-32:]).hexdigest()[:16]
    if prefix != KEY_ID.removeprefix("atlas-ed25519-"):
        sys.exit("self-test: pinned key id does not match the public key")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        self_test()
    else:
        main()
