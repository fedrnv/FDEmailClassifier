#!/usr/bin/env python3
"""Synthetic boundary tests for the private-stage resource checks."""
import unittest
import contextlib
import errno
import io
import stat
import types
from unittest import mock
import private_prepare


class IsolationLimitTests(unittest.TestCase):
    def test_unqualified_launcher_is_disabled(self):
        self.assertIs(private_prepare.LAUNCH_QUALIFIED, False)
        with mock.patch.object(private_prepare.os, 'geteuid', return_value=0, create=True), \
             mock.patch.object(private_prepare.os, 'umask', return_value=0), \
             mock.patch.object(private_prepare, 'private_directory') as directory, \
             mock.patch.object(private_prepare, 'check_isolation') as isolation, \
             mock.patch.object(private_prepare.protected_inputs, 'verify') as verify, \
             mock.patch.object(private_prepare.Path, 'mkdir') as mkdir, \
             contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(private_prepare.run_sanitized(private_prepare.main), 1)
        directory.assert_not_called()
        isolation.assert_not_called()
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


if __name__ == '__main__':
    unittest.main()
