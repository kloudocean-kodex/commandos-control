import copy
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import extract_fence
import plan_reconcile as relay
from validate_envelope import ValidationError, canonicalize

ISSUED_AT = "2026-12-06T07:48:52Z"
ISSUED = datetime(2026, 12, 6, 7, 48, 52, tzinfo=timezone.utc)
ISSUE = 2
DISPATCH_ID = 7453932384
TASK = {"schema": "commandos.task/v1", "task_id": "atlas-ping-0002", "kind": "ping", "params": {}}


def body(task: dict) -> str:
    return "/atlas-dispatch\n```json\n" + json.dumps(task) + "\n```"


class EnvelopeContractTests(unittest.TestCase):
    def envelope(self, **changes):
        record = {
            **TASK,
            "request_id": f"gha-{DISPATCH_ID}",
            "issued_at": ISSUED_AT,
            "reply_to": {"repo": relay.REPO, "issue": ISSUE},
            "origin": {"system": "chatgpt-dot", "actor": relay.OWNER},
        }
        record.update(changes)
        return json.dumps(record).encode("utf-8")

    def test_freshness_limits_are_inclusive_on_both_sides(self):
        for direction in (-1, 1):
            with self.subTest(direction=direction):
                boundary = ISSUED + direction * timedelta(minutes=10)
                original = canonicalize(self.envelope(), now=ISSUED)
                self.assertEqual(canonicalize(self.envelope(), now=boundary), original)
                expired = boundary + direction * timedelta(seconds=1)
                with self.assertRaisesRegex(ValidationError, "outside freshness window"):
                    canonicalize(self.envelope(), now=expired)

    def test_malformed_nested_values_are_cleanly_rejected(self):
        invalid = [
            ("reply_to", {"repo": relay.REPO, "issue": True}),
            ("reply_to", {"repo": relay.REPO, "issue": 2.0}),
            ("reply_to", {"repo": [], "issue": ISSUE}),
            ("reply_to", {"repo": relay.REPO, "issue": 0}),
            ("origin", {"system": {}, "actor": relay.OWNER}),
            ("origin", {"system": "chatgpt-dot", "actor": 7}),
            ("kind", False),
            ("params", []),
        ]
        for field, value in invalid:
            with self.subTest(field=field, value=value):
                with self.assertRaises(ValidationError):
                    canonicalize(self.envelope(**{field: value}), now=ISSUED)

    def test_exact_identifier_timestamp_and_url_syntax(self):
        invalid = [
            {"task_id": "atlas-ping-0002\n"},
            {"request_id": "gha-7453932384\n"},
            {"issued_at": "2026-2-06T07:48:52Z"},
            {"issued_at": "2026-02-30T07:48:52Z"},
            {"kind": "http_fetch", "params": {"url": "https://example.com/\n"}},
            {"kind": "http_fetch", "params": {"url": "https://unlisted.example/"}},
        ]
        for fields in invalid:
            with self.subTest(fields=fields):
                with self.assertRaises(ValidationError):
                    canonicalize(self.envelope(**fields), now=ISSUED)
        valid_public_url = {"url": "https://example.com/"}
        self.assertIn(b"https://example.com/", canonicalize(
            self.envelope(kind="http_fetch", params=valid_public_url), now=ISSUED
        ))

    def test_json_fence_and_envelope_reject_ambiguous_values(self):
        repeated = body(TASK).replace('"params": {}', '"params": {}, "params": {}')
        with self.assertRaisesRegex(ValidationError, "not JSON"):
            extract_fence.extract_task(repeated)
        for raw in (self.envelope(params={"test": float("nan")}), self.envelope().decode().encode("utf-16")):
            with self.subTest(raw=raw[:8]):
                with self.assertRaisesRegex(ValidationError, "not JSON"):
                    canonicalize(raw, now=ISSUED)
        with self.assertRaisesRegex(ValidationError, "first line"):
            extract_fence.extract_task(body(TASK).replace("/atlas-dispatch", "/atlas-dispatch "))
        self.assertEqual(extract_fence.extract_task(body(TASK).replace("\n", "\r\n"))[1], TASK)


class RelayReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.dispatch = relay._comment(
            DISPATCH_ID, body(TASK), relay.CONNECTOR_SLUG, relay.CONNECTOR_ID,
            relay.CONNECTOR_OWNER, ISSUED_AT,
        )
        self.envelope, self.digest, _, _ = relay.build_envelope(
            self.dispatch, relay.REPO, ISSUE, now=ISSUED
        )

    def receipt(self, comment_id, status, *, digest=None, issued=ISSUED_AT):
        return relay._comment(
            comment_id,
            f"<!-- atlas-relay:gha-{DISPATCH_ID} sha={digest or self.digest} http={status} issued_at={issued} -->",
            relay.ACTIONS_SLUG, relay.ACTIONS_ID, "github", ISSUED_AT, login="github-actions[bot]",
        )

    def plan(self, comments, *, now=ISSUED):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            entries = relay.plan(comments, relay.REPO, ISSUE, True, out, now=now)
            payloads = [path.read_bytes() for path in out.glob("envelope-*.json")]
            return entries, payloads

    def test_repeated_comment_snapshots_emit_one_envelope(self):
        copies = [copy.deepcopy(self.dispatch) for _ in range(4)]
        entries, payloads = self.plan(copies)
        self.assertEqual([entry["action"] for entry in entries], ["post"])
        self.assertEqual(payloads, [self.envelope])

    def test_conflicting_comment_snapshots_do_not_emit(self):
        revised = dict(self.dispatch, body=body(dict(TASK, task_id="atlas-ping-0003")))
        entries, payloads = self.plan([self.dispatch, revised])
        self.assertEqual([entry["reason"] for entry in entries], ["conflicting snapshots for comment id"])
        self.assertFalse(payloads)

    def test_later_transport_failure_cannot_erase_matching_acceptance(self):
        accepted = self.receipt(DISPATCH_ID + 1, "200")
        duplicate = self.receipt(DISPATCH_ID + 2, "503")
        entries, payloads = self.plan([duplicate, self.dispatch, accepted])
        self.assertEqual((entries, payloads), ([], []))

    def test_conflicting_receipt_time_or_hash_does_not_emit(self):
        for values in ({"digest": "ab" * 32}, {"issued": "2026-12-06T07:48:53Z"}):
            with self.subTest(receipt=values):
                entries, payloads = self.plan([self.dispatch, self.receipt(DISPATCH_ID + 1, "500", **values)])
                self.assertEqual(entries[0]["reason"], "conflicting envelope hash for request id")
                self.assertFalse(payloads)

    def test_transient_retry_reuses_original_bytes_and_expiry(self):
        send_failure = self.receipt(DISPATCH_ID + 1, "503")
        entries, payloads = self.plan([self.dispatch, send_failure], now=ISSUED + timedelta(minutes=9))
        self.assertEqual(payloads, [self.envelope])
        self.assertEqual(entries[0]["issued_at"], ISSUED_AT)
        entries, payloads = self.plan([self.dispatch, send_failure], now=ISSUED + timedelta(minutes=11))
        self.assertEqual(entries[0]["reason"], "issued_at outside freshness window")
        self.assertFalse(payloads)

    def test_definitive_failure_stops_even_after_transient_receipt(self):
        entries, payloads = self.plan([
            self.dispatch, self.receipt(DISPATCH_ID + 1, "401"), self.receipt(DISPATCH_ID + 2, "503")
        ])
        self.assertEqual((entries, payloads), ([], []))

    def test_fractional_edit_preserves_immutable_original_timestamp(self):
        edited = dict(
            self.dispatch, created_at=ISSUED_AT.replace("Z", ".001Z"),
            updated_at=ISSUED_AT.replace("Z", ".002Z"),
        )
        entries, payloads = self.plan([edited])
        self.assertEqual(entries[0]["reason"], "edited comment")
        self.assertFalse(payloads)

    def test_cursor_ack_prevents_reconciliation_replay(self):
        worker = relay._comment(
            DISPATCH_ID + 1, f"<!-- atlas-request:gha-{DISPATCH_ID} state=accepted -->",
            relay.CURSOR_SLUG, relay.CURSOR_ID, "cursor", ISSUED_AT,
        )
        entries, payloads = self.plan([self.dispatch, worker])
        self.assertEqual((entries, payloads), ([], []))


if __name__ == "__main__":
    unittest.main()
