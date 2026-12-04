import json
import os
import threading
import time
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

    def test_close_signals_session_during_wait_and_is_idempotent(self):
        class SyntheticHandle:
            def __init__(self):
                self.entered = threading.Event()
                self.stopped = threading.Event()
                self.closes = 0
            def classify(self, *_args, **_kwargs):
                self.entered.set()
                if not self.stopped.wait(2):
                    raise RuntimeError('synthetic timeout')
                raise fdec.CancelledError('classification cancelled')
            def close(self):
                self.closes += 1
                self.stopped.set()

        handle = SyntheticHandle()
        client = object.__new__(fdec.Classifier)
        client._handle = handle
        observed = []
        def wait_for_result():
            try:
                client.classify('Synthetic subject', 'Synthetic body')
            except Exception as error:
                observed.append(error)
        thread = threading.Thread(target=wait_for_result)
        thread.start()
        self.assertTrue(handle.entered.wait(2))
        client.close()
        thread.join(2)
        self.assertFalse(thread.is_alive())
        self.assertEqual(len(observed), 1)
        self.assertIsInstance(observed[0], fdec.CancelledError)
        client.close()
        self.assertEqual(handle.closes, 1)
        with self.assertRaises(fdec.ClassificationError):
            client.classify('Synthetic subject', 'Synthetic body')
        with self.assertRaises(fdec.ClassificationError):
            client.submit('Synthetic subject', 'Synthetic body')

    def test_submit_wraps_request_and_preserves_input_options(self):
        class SyntheticRequest:
            def __init__(self):
                self.cancelled = False
            def cancel(self):
                self.cancelled = True
            def result(self):
                return VALID
        class SyntheticHandle:
            def __init__(self):
                self.request = SyntheticRequest()
                self.args = None
            def submit(self, subject, body, **options):
                self.args = (subject, body, options)
                return self.request
        client = object.__new__(fdec.Classifier)
        handle = SyntheticHandle()
        client._handle = handle
        request = client.submit('Synthetic subject', 'Synthetic body', html=True, attempts=2)
        self.assertEqual(handle.args, ('Synthetic subject', 'Synthetic body', {'html': True, 'attempts': 2}))
        self.assertEqual(request.result()['topics'], ['work', 'finance'])
        request.cancel()
        self.assertTrue(handle.request.cancelled)

    @unittest.skipUnless(os.environ.get('FDEC_EXPECT_SYNTHETIC') == '1', 'test-only native fixture')
    def test_native_request_cross_thread_cancel_and_isolation(self):
        slow = fdec.ClassificationRequest(_native._synthetic_request(True))
        other = fdec.ClassificationRequest(_native._synthetic_request(False))
        started = threading.Event()
        finished = threading.Event()
        observed = []
        def wait_for_result():
            started.set()
            try:
                slow.result()
            except Exception as error:
                observed.append(error)
            finally:
                finished.set()
        thread = threading.Thread(target=wait_for_result)
        thread.start()
        try:
            self.assertTrue(started.wait(2))
            self.assertFalse(finished.wait(0.05))
            with self.assertRaises(fdec.ClassificationError):
                slow.result()
            self.assertEqual(other.result()['topics'], ['work'])
            slow.cancel()
            self.assertTrue(finished.wait(2))
            self.assertEqual(len(observed), 1)
            self.assertIsInstance(observed[0], fdec.CancelledError)
            with self.assertRaises(fdec.ClassificationError):
                slow.result()
            slow.cancel()
            other.cancel()
        finally:
            slow.cancel()
            thread.join(2)
        self.assertFalse(thread.is_alive())
        already_cancelled = fdec.ClassificationRequest(_native._synthetic_request(True))
        already_cancelled.cancel()
        with self.assertRaises(fdec.CancelledError):
            already_cancelled.result()

    def test_test_only_feature_is_explicit(self):
        expected = os.environ.get('FDEC_EXPECT_SYNTHETIC') == '1'
        self.assertEqual(hasattr(_native, '_synthetic_self_test'), expected)
        self.assertEqual(hasattr(_native, '_synthetic_request'), expected)
        self.assertEqual(hasattr(_native, '_synthetic_selected_request'), expected)
        self.assertEqual(hasattr(_native, '_synthetic_selected_classifier'), expected)
        self.assertEqual(hasattr(_native, 'SyntheticStartedSignal'), expected)
        with self.assertRaises(TypeError):
            _native.NativeRequest()
        if expected:
            result = fdec.parse_result(_native._synthetic_self_test())
            self.assertEqual(result['topics'], ['work'])
            self.assertEqual(result['status'], 'classified')
            for kind, error in [('timeout', TimeoutError), ('cancelled', fdec.CancelledError), ('busy', fdec.BusyError), ('unavailable', fdec.ModelUnavailableError), ('input', fdec.InvalidInputError)]:
                with self.subTest(kind=kind), self.assertRaises(error):
                    _native._synthetic_error(kind)

    @unittest.skipUnless(os.environ.get('FDEC_EXPECT_SYNTHETIC') == '1', 'test-only native fixture')
    def test_selected_worker_result_and_active_cancellation_through_python(self):
        def create(blocked):
            deadline = time.monotonic() + 2
            while True:
                try:
                    return _native._synthetic_selected_request(blocked)
                except fdec.BusyError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(0.005)

        with self.assertRaises(TypeError):
            _native._synthetic_selected_request(False, 'message text')
        native, _started = create(False)
        request = fdec.ClassificationRequest(native)
        result = request.result()
        self.assertEqual(result['topics'], ['finance'])
        self.assertEqual(result['priority'], 'urgent')
        self.assertEqual(result['suggested_action'], 'reply')
        self.assertEqual(result['security'], {'spam': 'flagged', 'phishing': 'clear', 'malware': 'unknown'})
        with self.assertRaises(fdec.ClassificationError):
            request.result()

        native, started = create(True)
        request = fdec.ClassificationRequest(native)
        errors = []
        finished = threading.Event()
        def wait_for_result():
            try:
                request.result()
            except Exception as error:
                errors.append(error)
            finally:
                finished.set()
        waiter = threading.Thread(target=wait_for_result)
        waiter.start()
        try:
            deadline = time.monotonic() + 2
            while not started.started() and time.monotonic() < deadline:
                time.sleep(0.005)
            self.assertTrue(started.started())
            self.assertFalse(finished.is_set())
            request.cancel()
            self.assertTrue(finished.wait(2))
            self.assertEqual(len(errors), 1)
            self.assertIsInstance(errors[0], fdec.CancelledError)
            with self.assertRaises(fdec.ClassificationError):
                request.result()
        finally:
            request.cancel()
            waiter.join(2)
        self.assertFalse(waiter.is_alive())

    @unittest.skipUnless(os.environ.get('FDEC_EXPECT_SYNTHETIC') == '1', 'test-only native fixture')
    def test_fixed_session_uses_submit_but_rejects_all_other_raw_input(self):
        def create(blocked):
            deadline = time.monotonic() + 2
            while True:
                try:
                    native, started = _native._synthetic_selected_classifier(blocked)
                    client = object.__new__(fdec.Classifier)
                    client._handle = native
                    return client, started
                except fdec.BusyError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(0.005)

        client, _started = create(False)
        try:
            for subject, body, html in [
                ('Synthetic subject ', 'Synthetic body', False),
                ('Synthetic subject', 'Synthetic body\n', False),
                ('Synthetic subject\x00', 'Synthetic body', False),
                ('Synthetic subject', 'Synthetic bodyé', False),
                ('Synthetic subject', 'Synthetic body', True),
                ('Synthetic subject', 'Synthetic body\ud800', False),
                ('Synthetic subject', '<p>Synthetic body</p>', True),
                ('private synthetic sentinel', 'Synthetic body', False),
            ]:
                for method in (client.submit, client.classify):
                    with self.subTest(method=method.__name__, html=html):
                        with self.assertRaises(fdec.InvalidInputError) as caught:
                            method(subject, body, html=html)
                        self.assertNotIn('private synthetic sentinel', str(caught.exception))
            result = client.submit('Synthetic subject', 'Synthetic body').result()
            self.assertEqual(result['topics'], ['finance'])
            self.assertEqual(client.classify('Synthetic subject', 'Synthetic body')['priority'], 'urgent')
        finally:
            client.close()
        with self.assertRaises(fdec.ClassificationError):
            client.submit('Synthetic subject', 'Synthetic body')

        client, started = create(True)
        request = client.submit('Synthetic subject', 'Synthetic body')
        try:
            deadline = time.monotonic() + 2
            while not started.started() and time.monotonic() < deadline:
                time.sleep(0.005)
            self.assertTrue(started.started())
            queued = client.submit('Synthetic subject', 'Synthetic body')
            with self.assertRaises(fdec.BusyError):
                client.submit('Synthetic subject', 'Synthetic body')
            request.cancel()
            queued.cancel()
            with self.assertRaises(fdec.CancelledError):
                request.result()
            with self.assertRaises(fdec.CancelledError):
                queued.result()
        finally:
            client.close()

if __name__ == '__main__':
    unittest.main()
