"""Request-bound Python checks using only public synthetic test vectors."""
import gc
import json
import os
from pathlib import Path
import pickle
import subprocess
import sys
import tempfile
import threading
import time
import unittest

import fdemailclassifier as fdec
from fdemailclassifier import _native
from test_candidate import fixture, hexdigest, encoded, OTHER_GRANT_SIGNATURE


@unittest.skipUnless(hasattr(_native, '_synthetic_bound_classifier'), 'test-only fixture disabled')
class BoundResultTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='fdec032-bound-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.manifest, self.description, self.signed, _ = fixture(self.root)
        self.candidate = fdec.prepare_candidate(
            str(self.root), 65536, 196608, self.manifest, hexdigest(self.manifest),
            self.description, 'und', self.signed)
        self.classifier = None
        self.addCleanup(lambda: self.classifier and self.classifier.close())

    def submit(self):
        if self.classifier is None:
            self.classifier, _ = _native._synthetic_bound_classifier(self.candidate, self.signed, False)
        return self.classifier.submit_bound('Synthetic subject', 'Synthetic body')

    def test_exact_input_one_shot_and_fresh_observation(self):
        request = self.submit()
        pending = request.wait()
        with self.assertRaises(fdec.ClassificationError):
            request.wait()
        with self.assertRaises(fdec.InvalidInputError):
            pending.bind('Synthetic subject', 'different', self.candidate, self.signed)
        with self.assertRaises(fdec.ClassificationError):
            pending.bind('Synthetic subject', 'Synthetic body', self.candidate, self.signed)

        pending = self.submit().wait()
        result = pending.bind('Synthetic subject', 'Synthetic body', self.candidate, self.signed)
        self.assertEqual(json.loads(result.classification_json(self.signed))['status'], 'classified')
        with self.assertRaises(fdec.ClassificationError):
            pending.bind('Synthetic subject', 'Synthetic body', self.candidate, self.signed)
        for bad in (dict(self.signed, now_utc_seconds=180),
                    dict(self.signed, minimum_status_revision=6),
                    dict(self.signed, status_signature=bytes(64))):
            with self.assertRaises(fdec.ModelUnavailableError):
                result.classification_json(bad)
        different = dict(self.signed)
        grant = json.loads(different['grant'])
        grant['grant_id'] = 'b' * 64
        different['grant'] = encoded(grant)
        different['grant_signature'] = OTHER_GRANT_SIGNATURE
        with self.assertRaises(fdec.ModelUnavailableError):
            result.classification_json(different)
        for cls in (fdec.BoundRequest, fdec.PendingBoundResult, fdec.BoundResult):
            with self.assertRaises(TypeError):
                cls()
        for value in (request, pending, result):
            with self.assertRaises((TypeError, pickle.PicklingError)):
                pickle.dumps(value)
        del value
        self.candidate = None
        gc.collect()
        with self.assertRaises(fdec.BusyError):
            fdec.prepare_candidate(str(self.root), 65536, 196608, self.manifest,
                                   hexdigest(self.manifest), self.description, 'und', self.signed)
        self.assertEqual(json.loads(result.classification_json(self.signed))['status'], 'classified')

    def test_invalid_fresh_status_consumes_result(self):
        pending = self.submit().wait()
        with self.assertRaises(fdec.ModelUnavailableError):
            pending.bind('Synthetic subject', 'Synthetic body', self.candidate,
                         dict(self.signed, now_utc_seconds=180))
        with self.assertRaises(fdec.ClassificationError):
            pending.bind('Synthetic subject', 'Synthetic body', self.candidate, self.signed)

    def test_normalized_html_and_truncation(self):
        pending = self.submit().wait()
        with self.assertRaises(TypeError):
            pending.bind('Synthetic subject', 'Synthetic body', object(), self.signed)
        result = pending.bind('Synthetic subject', '<p>Synthetic body</p>', self.candidate,
                              self.signed, html=True)
        self.assertEqual(json.loads(result.classification_json(self.signed))['status'], 'classified')
        pending = self.submit().wait()
        long_body = 'Synthetic body' + 'x' * 200001
        self.assertTrue(fdec.prepare_fields('Synthetic subject', long_body).body_truncated)
        with self.assertRaises(fdec.InvalidInputError):
            pending.bind('Synthetic subject', long_body, self.candidate, self.signed)
        with self.assertRaises(fdec.ClassificationError):
            pending.bind('Synthetic subject', 'Synthetic body', self.candidate, self.signed)

    def test_unbound_runtime_never_yields_bound_output(self):
        native, _ = _native._synthetic_selected_classifier(False)
        try:
            with self.assertRaises(fdec.ModelUnavailableError):
                native.submit_bound('Synthetic subject', 'Synthetic body')
        finally:
            native.close()

    def test_cancellation(self):
        native, started = _native._synthetic_bound_classifier(self.candidate, self.signed, True)
        try:
            request = native.submit_bound('Synthetic subject', 'Synthetic body')
            outcomes = []
            def wait():
                try:
                    request.wait()
                except BaseException as error:
                    outcomes.append(error)
            thread = threading.Thread(target=wait)
            thread.start()
            deadline = time.monotonic() + 2
            while not (started.started() and request._synthetic_wait_taken()) and time.monotonic() < deadline:
                time.sleep(0.002)
            self.assertTrue(started.started())
            self.assertTrue(request._synthetic_wait_taken())
            request.cancel()
            thread.join(3)
            self.assertFalse(thread.is_alive())
            self.assertEqual(len(outcomes), 1)
            self.assertIsInstance(outcomes[0], fdec.CancelledError)
            with self.assertRaises(fdec.ClassificationError):
                request.wait()
        finally:
            native.close()

    @unittest.skipUnless(hasattr(os, 'fork'), 'POSIX fork is unavailable')
    def test_inherited_active_and_completed_handles_fail_closed(self):
        script = r'''
import gc, os, signal, sys, tempfile, threading, time
from pathlib import Path
import fdemailclassifier as fdec
from fdemailclassifier import _native
from test_candidate import fixture, hexdigest
mode = sys.argv[1]
with tempfile.TemporaryDirectory(prefix='fdec032-bound-fork-') as name:
    root = Path(name)
    manifest, description, signed, _ = fixture(root)
    candidate = fdec.prepare_candidate(str(root), 65536, 196608, manifest,
                                       hexdigest(manifest), description, 'und', signed)
    native, started = _native._synthetic_bound_classifier(candidate, signed, mode == 'active')
    req = native.submit_bound('Synthetic subject', 'Synthetic body')
    req_child = None
    pending = result = None
    errors = []
    thread = None
    if mode == 'active':
        def wait():
            try: req.wait()
            except BaseException as error: errors.append(error)
        thread = threading.Thread(target=wait)
        thread.start()
        deadline = time.monotonic() + 2
        while not (started.started() and req._synthetic_wait_taken()) and time.monotonic() < deadline: time.sleep(.002)
        if not started.started() or not req._synthetic_wait_taken(): raise RuntimeError('worker or waiter did not start')
        req_child = native.submit_bound('Synthetic subject', 'Synthetic body')
    else:
        pending = req.wait()
        req2 = native.submit_bound('Synthetic subject', 'Synthetic body')
        result = req2.wait().bind('Synthetic subject', 'Synthetic body', candidate, signed)
    pid = os.fork()
    if pid == 0:
        try:
            operations = [req.cancel, native.close, lambda: candidate.observe_use(signed)]
            if req_child is not None: operations.append(req_child.cancel)
            if pending is not None:
                operations.extend([lambda: pending.bind('Synthetic subject', 'Synthetic body', candidate, signed),
                                   lambda: result.classification_json(signed)])
            for operation in operations:
                try: operation()
                except fdec.ModelUnavailableError: continue
                os._exit(2)
            del operations, operation
            del req, req_child, native, candidate, pending, result
            gc.collect()
            os._exit(0)
        except BaseException:
            os._exit(3)
    deadline = time.monotonic() + 5
    while True:
        ready, status = os.waitpid(pid, os.WNOHANG)
        if ready:
            if not os.WIFEXITED(status) or os.WEXITSTATUS(status): raise RuntimeError('child failed')
            break
        if time.monotonic() >= deadline:
            os.kill(pid, signal.SIGKILL); os.waitpid(pid, 0); raise RuntimeError('child timed out')
        time.sleep(.01)
    if thread is not None:
        req.cancel(); thread.join(3)
        if thread.is_alive() or len(errors) != 1 or not isinstance(errors[0], fdec.CancelledError):
            raise RuntimeError('parent cancellation failed')
    else:
        if json.loads(result.classification_json(signed))['status'] != 'classified':
            raise RuntimeError('parent result changed')
    native.close()
'''
        # The child uses the same fixed public fixture and never receives real mail.
        script = 'import json\n' + script
        env = os.environ.copy()
        env['PYTHONPATH'] = os.pathsep.join((str(Path(__file__).resolve().parent),
                                            str(Path(fdec.__file__).resolve().parent.parent)))
        for mode in ('active', 'completed'):
            subprocess.run([sys.executable, '-B', '-c', script, mode], env=env, check=True, timeout=15)
