import json
import os
import unittest

import fdemailclassifier as fdec
from fdemailclassifier import _native

VALID = '{"schema_version":"1","status":"classified","topics":["work","finance"],"priority":"high","security":{"spam":"clear","phishing":"unknown","malware":"unknown"},"suggested_action":"review"}'

class PythonBindingTests(unittest.TestCase):
    def test_round_trip_and_distinct_unknown(self):
        value = fdec.parse_result(VALID)
        self.assertEqual(value["topics"], ["work", "finance"])
        self.assertEqual(value["security"]["phishing"], "unknown")
        unknown = json.loads(VALID)
        unknown.update(status="unknown", topics=[], priority="unknown", suggested_action="review")
        self.assertEqual(fdec.parse_result(json.dumps(unknown))["topics"], [])

    def test_rejects_malformed_and_duplicate_without_echo(self):
        for raw in ('{"schema_version":"1","schema_version":"1"}', VALID.replace('"finance"', '"work"'), VALID.replace('"1"', '"2"', 1), '{secret'):
            with self.subTest(raw=raw), self.assertRaises(fdec.InvalidInputError) as caught:
                fdec.parse_result(raw)
            self.assertNotIn('secret', str(caught.exception))
        with self.assertRaises(fdec.InvalidInputError):
            fdec.parse_result('x' * 17000)

    def test_preparation_does_not_expose_text_in_repr(self):
        email = fdec.prepare_fields('Private subject', '<p>Hello</p><script>hidden</script>', html=True)
        self.assertEqual(email.body, 'Hello')
        self.assertNotIn('Private subject', repr(email))
        self.assertNotIn('Hello', repr(email))
        mime = b'Subject: Synthetic\r\nContent-Type: text/plain; charset=utf-8\r\n\r\nHello'
        self.assertEqual(fdec.prepare_mime(mime).body, 'Hello')
        with self.assertRaises(fdec.InvalidInputError):
            fdec.prepare_fields('', '')

    def test_invalid_unicode_does_not_attach_private_input(self):
        marker = 'SYNTHETIC_PRIVATE_SENTINEL'
        bad = '\ud800' + marker
        calls = (lambda: fdec.prepare_fields(bad, 'body'), lambda: fdec.prepare_fields('subject', bad),
                 lambda: fdec.parse_result(bad), lambda: _native.prepare_fields(bad, 'body', False),
                 lambda: _native.validate_result(bad), lambda: _native.prepare_mime(bad))
        for call in calls:
            with self.assertRaises(fdec.InvalidInputError) as caught:
                call()
            error = caught.exception
            self.assertNotIn(marker, str(error))
            self.assertFalse(hasattr(error, 'object'))
            self.assertIsNone(error.__context__)

    def test_unadmitted_model_fails_closed(self):
        with self.assertRaises(fdec.ModelUnavailableError):
            fdec.Classifier()

    def test_test_only_feature_is_explicit(self):
        expected = os.environ.get('FDEC_EXPECT_SYNTHETIC') == '1'
        self.assertEqual(hasattr(_native, '_synthetic_self_test'), expected)
        if expected:
            result = fdec.parse_result(_native._synthetic_self_test())
            self.assertEqual(result['topics'], ['work'])
            self.assertEqual(result['status'], 'classified')
            for kind, error in [('timeout', TimeoutError), ('cancelled', fdec.CancelledError), ('busy', fdec.BusyError), ('unavailable', fdec.ModelUnavailableError), ('input', fdec.InvalidInputError)]:
                with self.subTest(kind=kind), self.assertRaises(error):
                    _native._synthetic_error(kind)

if __name__ == '__main__':
    unittest.main()
