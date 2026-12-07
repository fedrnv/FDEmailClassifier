#!/usr/bin/env python3
"""Synthetic status checks before pinning reconciled preparation."""
import importlib.util
import hashlib
import json
import stat
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

spec = importlib.util.spec_from_file_location('capture_pin', Path(__file__).with_name('capture-preparation-pin.py'))
capture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(capture)


class CaptureTests(unittest.TestCase):
    def test_only_stopped_known_unit_is_quiescent(self):
        good = {'LoadState': 'not-found', 'ActiveState': 'inactive', 'SubState': 'dead', 'ControlGroup': ''}
        self.assertTrue(capture.unit_quiescent(good))
        self.assertTrue(capture.unit_quiescent(dict(good, LoadState='loaded')))
        for value in (dict(good, LoadState='error'), dict(good, ActiveState='active', SubState='exited'),
                      dict(good, ControlGroup='/system.slice/example.service'),
                      {key: val for key, val in good.items() if key != 'ControlGroup'}, dict(good, Other='extra')):
            self.assertFalse(capture.unit_quiescent(value))

    def test_positive_unit_identity_is_required(self):
        stopped = {'LoadState': 'not-found', 'ActiveState': 'inactive', 'SubState': 'dead', 'ControlGroup': ''}
        positive = {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited',
                    'Result': 'success', 'ExecMainCode': '1', 'ExecMainStatus': '0',
                    'ControlGroup': '', 'InvocationID': 'f8d1df784bf849bbb02146f6f6cddcca'}
        with mock.patch.object(capture.os.path, 'lexists', return_value=False), \
             mock.patch.object(capture, 'unit_status', side_effect=[stopped, positive]):
            capture.ensure_quiescent()
        with mock.patch.object(capture.os.path, 'lexists', return_value=False), \
             mock.patch.object(capture, 'unit_status', side_effect=[stopped, dict(positive, InvocationID='f' * 32)]):
            with self.assertRaises(RuntimeError):
                capture.ensure_quiescent()

    def test_changed_state_before_save_retains_no_pin(self):
        unit, manifest, nonce, invocation, pid = capture.UNIT, capture.MANIFEST, 'a' * 64, 'b' * 32, 42
        encode = lambda value: json.dumps(value, sort_keys=True, separators=(',', ':')).encode('ascii')
        preparation = b'invented preparation'
        gate = encode({'schema': 'fdec313-stage-gate/v1', 'unit': unit, 'pid': pid, 'nonce': nonce,
                       'manifest': manifest, 'invocation': invocation})
        receipt = encode({'schema': 'fdec313-private-stage-completion/v1', 'phase': 'complete',
                          'unit': unit, 'pid': pid, 'nonce': nonce, 'manifest': manifest,
                          'invocation': invocation, 'preparation_sha256': hashlib.sha256(preparation).hexdigest()})
        terminal = encode({'schema': 'fdec313-stage-terminal/v1', 'unit': unit, 'phase': 'complete',
                           'manifest': manifest, 'nonce': nonce, 'invocation': invocation,
                           'artifact_sha256': hashlib.sha256(receipt).hexdigest(),
                           'preparation_sha256': hashlib.sha256(preparation).hexdigest(),
                           'gate_sha256': hashlib.sha256(gate).hexdigest(), 'cgroup_state': 'empty',
                           'terminal_state': {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited',
                                              'Result': 'success', 'ExecMainCode': '1', 'ExecMainStatus': '0',
                                              'ControlGroup': '', 'InvocationID': invocation}})
        files = {capture.ROOT / (unit + '-gate.json'): gate,
                 capture.ROOT / 'private-prepared-v1' / 'stage-completion.json': receipt,
                 capture.ROOT / 'private-prepared-v1' / 'preparation.json': preparation,
                 capture.ROOT / (unit + '-terminal.json'): terminal,
                 capture.ROOT / 'technical-output.sha256': b'invented technical output manifest'}
        with mock.patch.object(capture, 'ensure_quiescent', side_effect=[None, RuntimeError('changed')]), \
             mock.patch.object(capture, 'read', side_effect=lambda path: files[path]), \
             mock.patch.object(capture.os, 'open') as open_file:
            with self.assertRaises(RuntimeError):
                capture.capture()
        open_file.assert_not_called()

    def test_busy_controller_lock_refuses_capture(self):
        directory = types.SimpleNamespace(st_mode=stat.S_IFDIR | 0o700, st_uid=0)
        lock_info = types.SimpleNamespace(st_mode=stat.S_IFREG | 0o600, st_uid=0, st_nlink=1)
        lock_file = mock.MagicMock()
        lock_file.__enter__.return_value = lock_file
        lock_file.fileno.return_value = 42
        fcntl = types.SimpleNamespace(LOCK_EX=2, LOCK_NB=4, flock=mock.Mock(side_effect=BlockingIOError()))
        with mock.patch.dict(sys.modules, {'fcntl': fcntl}), \
             mock.patch.object(capture.os, 'geteuid', return_value=0, create=True), \
             mock.patch.object(capture.os, 'umask'), \
             mock.patch.object(capture.os, 'O_NOFOLLOW', 0, create=True), \
             mock.patch.object(capture.os, 'O_CLOEXEC', 0, create=True), \
             mock.patch.object(capture.Path, 'lstat', return_value=directory), \
             mock.patch.object(capture.Path, 'resolve', autospec=True, side_effect=lambda path, **_: path), \
             mock.patch.object(capture.os, 'open', return_value=42), \
             mock.patch.object(capture.os, 'fdopen', return_value=lock_file), \
             mock.patch.object(capture.os, 'fstat', return_value=lock_info), \
             mock.patch.object(capture, 'capture') as action:
            with self.assertRaises(BlockingIOError):
                capture.main()
        action.assert_not_called()


if __name__ == '__main__':
    unittest.main()
