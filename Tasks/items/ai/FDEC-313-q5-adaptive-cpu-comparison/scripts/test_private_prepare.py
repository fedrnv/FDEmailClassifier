#!/usr/bin/env python3
"""Synthetic boundary tests for the private-stage resource checks."""
import unittest
import contextlib
import errno
import hashlib
import io
import json
import stat
import types
from unittest import mock
import private_prepare
import guard_tools


class IsolationLimitTests(unittest.TestCase):
    def test_private_input_is_not_read_when_isolation_fails(self):
        self.assertIs(private_prepare.LAUNCH_QUALIFIED, True)
        with mock.patch.object(private_prepare.os, 'geteuid', return_value=0, create=True), \
             mock.patch.object(private_prepare.os, 'umask', return_value=0), \
             mock.patch.object(private_prepare, 'private_directory') as directory, \
             mock.patch.object(private_prepare, 'check_isolation', side_effect=RuntimeError()) as isolation, \
             mock.patch.object(private_prepare.protected_inputs, 'verify') as verify, \
             mock.patch.object(private_prepare.Path, 'mkdir') as mkdir, \
             contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(private_prepare.run_sanitized(lambda: private_prepare.main('a' * 64, 'b' * 64)), 1)
        self.assertEqual(directory.call_count, 2)
        isolation.assert_called_once()
        verify.assert_not_called()
        mkdir.assert_not_called()

    def test_exact_memory_and_bounded_cpu(self):
        good = (str(9 * 1024**3), '0', '200000 100000', '128')
        self.assertTrue(private_prepare.limits_ok(*good))
        for args in (
            ('max', good[1], good[2], good[3]),
            (good[0], '1', good[2], good[3]),
            (good[0], good[1], '200001 100000', good[3]),
            (good[0], good[1], 'max 100000', good[3]),
            (good[0], good[1], good[2], '129'),
            (good[0], good[1], '0 100000', good[3]),
        ):
            self.assertFalse(private_prepare.limits_ok(*args))

    def test_missing_or_invalid_gate_never_reads_protected_inputs(self):
        for read_result, error in ((FileNotFoundError(), FileNotFoundError), (b'{}', ValueError)):
            with self.subTest(error=error.__name__), \
                 mock.patch.object(private_prepare.os, 'geteuid', return_value=0, create=True), \
                 mock.patch.object(private_prepare.os, 'umask', return_value=0), \
                 mock.patch.object(private_prepare, 'private_directory'), \
                 mock.patch.object(private_prepare, 'check_isolation'), \
                 mock.patch.object(private_prepare.protected_inputs, 'read_private',
                                   side_effect=read_result if isinstance(read_result, Exception) else None,
                                   return_value=read_result if isinstance(read_result, bytes) else None), \
                 mock.patch.object(private_prepare.protected_inputs, 'verify') as verify, \
                 mock.patch.object(private_prepare.Path, 'mkdir') as mkdir:
                with self.assertRaises(error):
                    private_prepare.main('a' * 64, 'b' * 64)
            verify.assert_not_called()
            mkdir.assert_not_called()

    def test_error_text_is_not_exposed(self):
        output = io.StringIO()
        def fail():
            raise RuntimeError('PRIVATE_SENTINEL')
        with contextlib.redirect_stderr(output):
            code = private_prepare.run_sanitized(fail)
        self.assertEqual(code, 1)
        self.assertNotIn('PRIVATE_SENTINEL', output.getvalue())
        self.assertIn('Private preparation failed', output.getvalue())

    def test_denied_new_sockets_and_unexpected_socket_access(self):
        attempts = []
        def denied(family, kind):
            attempts.append((family, kind))
            raise OSError(errno.EPERM, 'denied')
        private_prepare.reject_new_sockets((1, 2), (3, 4, 5, 6), denied)
        self.assertEqual(len(attempts), 8)
        trial = mock.Mock()
        with self.assertRaises(RuntimeError):
            private_prepare.reject_new_sockets((1,), (3,), lambda *_: trial)
        trial.close.assert_called_once()
        def permits_last(_family, kind):
            if kind == 6:
                return trial
            raise OSError(errno.EPERM, 'denied')
        with self.assertRaises(RuntimeError):
            private_prepare.reject_new_sockets((1,), (3, 4, 5, 6), permits_last)
        def unexpected(*_):
            raise OSError(errno.EIO, 'unexpected')
        with self.assertRaises(OSError):
            private_prepare.reject_new_sockets((1,), (3,), unexpected)

    def test_inherited_socket_is_refused(self):
        file_fd = mock.Mock()
        file_fd.stat.return_value = types.SimpleNamespace(st_mode=stat.S_IFREG)
        socket_fd = mock.Mock()
        socket_fd.stat.return_value = types.SimpleNamespace(st_mode=stat.S_IFSOCK)
        vanished_fd = mock.Mock()
        vanished_fd.stat.side_effect = FileNotFoundError()
        private_prepare.reject_inherited_sockets([file_fd, vanished_fd])
        with self.assertRaises(RuntimeError):
            private_prepare.reject_inherited_sockets([file_fd, socket_fd])

    def test_reconstructs_guard_from_pinned_synthetic_sources(self):
        base, first, second = 'a' * 64, 'b' * 64, 'c' * 64
        selected = (guard_tools.HEADER + f'\ngeneral-833 {base} {first}'
                    + f'\ngeneral-1234 {base} {second}\nsecurity {base} -\n').encode()
        technical = (guard_tools.HEADER + f'\ngeneral-833 {guard_tools.TECH_BASE} {guard_tools.TECH_FIRST}'
                     + f'\ngeneral-1234 {guard_tools.TECH_BASE} {guard_tools.TECH_SECOND}'
                     + f'\nsecurity {guard_tools.TECH_BASE} -\n').encode()
        metadata = {'q5_sha256': base, 'q5_size': 42}
        manifest = {'files': [{'path': 'providers/833_step650/adapter-f16.gguf', 'sha256': first},
                              {'path': 'providers/1234_step960/adapter-f16.gguf', 'sha256': second}]}
        files = {private_prepare.protected_inputs.Q5 / 'guard-list.txt': selected,
                 private_prepare.protected_inputs.Q5 / 'selected' / 'manifest.bin': json.dumps(manifest).encode(),
                 private_prepare.protected_inputs.Q5 / 'selected' / 'metadata.json': json.dumps(metadata).encode(),
                 private_prepare.TECH_GUARD: technical}
        with mock.patch.object(private_prepare.protected_inputs, 'read_private', side_effect=lambda path: files[path]), \
             mock.patch.object(private_prepare, 'TECH_GUARD_SHA', hashlib.sha256(technical).hexdigest()):
            self.assertEqual(private_prepare.expected_guard(),
                             guard_tools.build_guard(selected, manifest, metadata, technical))
            files[private_prepare.TECH_GUARD] = technical + b'modified'
            with self.assertRaises(RuntimeError):
                private_prepare.expected_guard()


if __name__ == '__main__':
    unittest.main()
