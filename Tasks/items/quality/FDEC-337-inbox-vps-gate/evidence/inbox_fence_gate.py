"""Exercise the frozen SDK and committed FDFiles boundaries in one owned fixture."""

from contextlib import closing
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import fdemailclassifier as fdec

from corpus import corpus
from run import CONFIG, authority, check_result, digest, fit
from fdfiles.fdec_mail_queue import FdecMailQueue
from fdfiles.fdec_mail_results import FdecMailResults
from tests import test_mail_settings as settings_fixture
from tests.test_web import WebFixture


class InboxFenceGate(WebFixture, unittest.TestCase):
    def setUp(self):
        self.setup_web()
        self.settings = self.app.mail_settings
        settings_fixture.MailSettingsTests.add(self)
        self.login()

    def assert_inbox_available(self):
        category = self.call("GET", "/api/mail/fdec-categories?group=group-work")
        self.assertEqual(category["status"], 503)
        self.assertEqual(json.loads(category["body"]), {"error": "classification_unavailable"})
        inbox = self.call("GET", "/api/mail/inbox")
        self.assertEqual(inbox["status"], 200)
        self.assertEqual([item["message_id"] for item in json.loads(inbox["body"])["messages"]],
                         ["gate-message"])

    def test_rejection_revocation_and_populated_inbox(self):
        item = next(case for case in corpus() if case["expected"] is not None and not case["html"])
        subject, body = item["subject"], item["body"]
        mail = self.settings.mail
        mail.upsert_folder(self.alice, "mail-1", "inbox", remote_id="gate-inbox",
                           name="Inbox", kind="inbox")
        mail.upsert_message(self.alice, "mail-1", "gate-message", remote_id="gate-remote",
                            folder_remote_id="gate-inbox", subject=subject, body_text=body,
                            sender="sender@example.test", recipients=("reader@example.test",),
                            preview="Synthetic Inbox gate preview", received_at=10)
        store = FdecMailResults(mail)
        store.set_processing(self.alice, enabled=True, expected_revision=0)
        queue = FdecMailQueue(store)

        artifact = fit()
        model_identity = digest(artifact)
        with TemporaryDirectory() as signer_scratch:
            signed, revoked = authority(artifact, signer_scratch)
            self.assertEqual(list(Path(signer_scratch).iterdir()), [])
            with self.assertRaises(fdec.ModelUnavailableError):
                fdec.prepare_compact_topics_candidate(artifact + b" ", signed)
            self.assert_inbox_available()

            self.assertTrue(queue.enqueue(self.alice, "mail-1", "gate-message", model_identity))
            lease = queue.claim(self.alice, "mail-1", "gate-message")
            self.assertIsNotNone(lease)
            candidate = fdec.prepare_compact_topics_candidate(artifact, signed)
            session = candidate.start_host_controlled(signed, **CONFIG)
            try:
                request = session.submit_bound(subject, body, signed)
                bound = request.wait().bind(subject, body, candidate, signed, request=request)
                result = bound.classification_json(signed)
                parsed = fdec.parse_result(result)
                check_result(parsed)
                self.assertEqual(parsed["topics"], [item["expected"]])

                with self.assertRaises(fdec.ModelUnavailableError):
                    bound.classification_json(revoked)
                with self.assertRaises(fdec.ModelUnavailableError):
                    session.submit_bound(subject, body, signed)
                _enabled, revision = store.processing_state(self.alice)
                store.set_processing(self.alice, enabled=False, expected_revision=revision)
                self.assertFalse(queue.complete(self.alice, lease, model_identity, result.encode("utf-8")))
                with closing(mail._connect()) as connection:
                    self.assertEqual(connection.execute(
                        "SELECT COUNT(*) FROM mail_fdec_results").fetchone()[0], 0)
                self.assert_inbox_available()
            finally:
                session.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
