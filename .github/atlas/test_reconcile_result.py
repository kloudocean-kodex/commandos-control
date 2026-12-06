import functools
import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import plan_reconcile
import reconcile_result
import verify_result

ISSUE = 2
ISSUED = "2026-01-01T12:00:00Z"
REQUEST = "gha-10000001"
TASK = "atlas-ping-0001"
ISSUE_URL = f"https://api.github.com/repos/{plan_reconcile.REPO}/issues/{ISSUE}"


def comment(comment_id, body, slug, app_id, app_owner, author=plan_reconcile.OWNER):
    return {
        "id": comment_id,
        "body": body,
        "issue_url": ISSUE_URL,
        "created_at": ISSUED,
        "updated_at": ISSUED,
        "author_association": "OWNER",
        "user": {"login": author},
        "performed_via_github_app": {"slug": slug, "id": app_id, "owner": {"login": app_owner}},
    }


class ReconcileTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.private_key = subprocess.run(
            ["openssl", "genpkey", "-algorithm", "ED25519"],
            check=True, capture_output=True, text=True,
        ).stdout
        cls.public_key = subprocess.run(
            ["openssl", "pkey", "-pubout"],
            input=cls.private_key, check=True, capture_output=True, text=True,
        ).stdout

    def setUp(self):
        task = {"schema": "commandos.task/v1", "task_id": TASK, "kind": "ping", "params": {}}
        body = "/atlas-dispatch\n```json\n" + json.dumps(task) + "\n```"
        self.dispatch = comment(10000001, body, "chatgpt-codex-connector", 1144995, "openai")
        _, self.digest, _, _ = plan_reconcile.build_envelope(
            self.dispatch, plan_reconcile.REPO, ISSUE, historical=True
        )
        relay_body = f"<!-- atlas-relay:{REQUEST} sha={self.digest} http=200 issued_at={ISSUED} -->"
        self.relay = comment(10000002, relay_body, "github-actions", 15368, "github", "github-actions[bot]")
        self.ack = comment(10000003, f"<!-- atlas-request:{REQUEST} state=accepted -->", "cursor", 1210556, "cursor")
        self.comments = [self.dispatch, self.relay, self.ack]

    def result_comment(self, **changes):
        statement = {
            "schema": "commandos.result/v1",
            "key_id": verify_result.KEY_ID,
            "request_id": REQUEST,
            "task_id": TASK,
            "kind": "ping",
            "status": "ok",
            "envelope_sha256": self.digest,
            "evidence_sha256": "ab" * 32,
            "finished_at": "2026-01-01T12:00:01Z",
        }
        statement.update(changes)
        canonical = json.dumps(statement, sort_keys=True, separators=(",", ":"))
        signature = verify_result._sign(self.private_key, canonical)
        body = f"<!-- atlas-request:{REQUEST} state=done -->\n<!-- atlas-result:{canonical} sig={signature} -->"
        return comment(10000004, body, "cursor", 1210556, "cursor")

    def reconcile(self, comments, *, private_evidence=None):
        verifier = functools.partial(verify_result.verify, public_pem=self.public_key)
        with patch.object(reconcile_result, "verify", verifier):
            return reconcile_result.reconcile(
                comments, ISSUE, self.dispatch["id"], private_evidence=private_evidence
            )

    def test_historical_poll_leaves_freshness_enforced_for_dispatch(self):
        envelope, _, _, reason = plan_reconcile.build_envelope(self.dispatch, plan_reconcile.REPO, ISSUE)
        self.assertIsNone(envelope)
        self.assertEqual(reason, "issued_at outside freshness window")
        state = self.reconcile(self.comments)
        self.assertTrue(state["transport_accepted"])
        self.assertEqual(state["acknowledgement_comment_id"], self.ack["id"])
        self.assertIsNone(state["signed_statement"])

    def test_authentic_result(self):
        state = self.reconcile(self.comments + [self.result_comment()])
        self.assertEqual(state["signed_statement"]["status"], "ok")
        self.assertFalse(state["private_evidence_verified"])

    def test_private_evidence_matches_only_the_verified_signed_digest(self):
        payload = b"original synthetic evidence\n"
        result = self.result_comment(evidence_sha256=hashlib.sha256(payload).hexdigest())
        comments = self.comments + [result]
        with tempfile.TemporaryDirectory() as directory:
            artifact = Path(directory) / "evidence.txt"
            artifact.write_bytes(payload)
            state = self.reconcile(comments, private_evidence=artifact)
            self.assertTrue(state["private_evidence_verified"])
            with self.assertRaisesRegex(ValueError, "requires a verified signed result"):
                self.reconcile(self.comments, private_evidence=artifact)
            artifact.write_bytes(payload.rstrip())
            with self.assertRaisesRegex(ValueError, "SHA-256 disagrees"):
                self.reconcile(comments, private_evidence=artifact)

    def test_manual_and_cross_issue_markers_are_ignored(self):
        manual = dict(self.result_comment(), performed_via_github_app=None)
        foreign = dict(self.result_comment(), issue_url=ISSUE_URL + "8")
        state = self.reconcile(self.comments + [manual, foreign])
        self.assertIsNone(state["signed_statement"])

    def test_duplicate_result_is_rejected(self):
        original = self.result_comment()
        copy = dict(original, id=10000005)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.reconcile(self.comments + [original, copy])

    def test_signed_wrong_task_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "task ID or kind"):
            self.reconcile(self.comments + [self.result_comment(task_id="other-task")])

    def test_result_requires_acknowledgement_and_relay(self):
        with self.assertRaisesRegex(ValueError, "acknowledgement"):
            self.reconcile([self.dispatch, self.relay, self.result_comment()])
        with self.assertRaisesRegex(ValueError, "HTTP 200"):
            self.reconcile([self.dispatch, self.ack, self.result_comment()])


if __name__ == "__main__":
    unittest.main()
