#!/usr/bin/env python3
"""Synthetic child lifecycle and partial-output retention checks."""
import os
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock
import bounded_child


class BoundedChildTests(unittest.TestCase):
    def setUp(self):
        self.usage = types.SimpleNamespace(ru_maxrss=123, ru_utime=1.5, ru_stime=0.25)
        self.child = types.SimpleNamespace(pid=42, returncode=None)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.log = Path(self.tmp.name) / 'child.log'

    def execute(self, waits, times, exitcode=0):
        with mock.patch.object(bounded_child.os, 'O_NOFOLLOW', 0, create=True), \
             mock.patch.object(bounded_child.os, 'WNOHANG', 1, create=True), \
             mock.patch.object(bounded_child.signal, 'SIGKILL', 9, create=True), \
             mock.patch.object(bounded_child.os, 'wait4', side_effect=waits, create=True), \
             mock.patch.object(bounded_child.os, 'killpg', create=True) as kill, \
             mock.patch.object(bounded_child.os, 'waitstatus_to_exitcode', return_value=exitcode, create=True), \
             mock.patch.object(bounded_child.subprocess, 'Popen', return_value=self.child):
            result = bounded_child.run(['invented'], {}, self.tmp.name, self.log, 1.0,
                                       clock=iter(times).__next__, sleep=lambda _: None)
        return result, kill.call_count

    def test_success_and_failure_are_recorded(self):
        result, calls = self.execute([(42, 0, self.usage)], [0.0, 0.1, 0.2])
        self.assertEqual((result['outcome'], result['returncode'], calls), ('success', 0, 0))
        self.assertEqual(result['child_peak_rss_bytes'], 123 * 1024)
        with tempfile.TemporaryDirectory() as second:
            self.log = Path(second) / 'child.log'
            result, _ = self.execute([(42, 256, self.usage)], [0.0, 0.1, 0.2], 1)
            self.assertEqual((result['outcome'], result['returncode']), ('failure', 1))

    def test_timeout_kills_reaps_and_retains_log(self):
        result, calls = self.execute([(0, 0, None), (0, 0, None), (42, 9, self.usage)],
                                     [0.0, 0.1, 1.1, 1.2], -9)
        self.assertEqual((result['outcome'], result['returncode'], calls), ('timeout', -9, 1))
        self.assertTrue(self.log.exists())

    def test_completion_observed_after_deadline_is_timeout(self):
        result, calls = self.execute([(42, 0, self.usage)], [0.0, 1.1, 1.2])
        self.assertEqual((result['outcome'], result['returncode'], calls), ('timeout', 0, 0))

    def test_clock_exception_after_spawn_kills_reaps_and_flushes(self):
        clock = mock.Mock(side_effect=[0.0, RuntimeError('clock failed')])
        with mock.patch.object(bounded_child.os, 'O_NOFOLLOW', 0, create=True), \
             mock.patch.object(bounded_child.os, 'WNOHANG', 1, create=True), \
             mock.patch.object(bounded_child.signal, 'SIGKILL', 9, create=True), \
             mock.patch.object(bounded_child.os, 'wait4', side_effect=[(0, 0, None), (42, 9, self.usage)], create=True) as wait, \
             mock.patch.object(bounded_child.os, 'killpg', create=True) as kill, \
             mock.patch.object(bounded_child.os, 'fsync', wraps=os.fsync) as sync, \
             mock.patch.object(bounded_child.subprocess, 'Popen', return_value=self.child):
            with self.assertRaises(RuntimeError):
                bounded_child.run(['invented'], {}, self.tmp.name, self.log, 1.0, clock=clock)
        kill.assert_called_once()
        self.assertEqual(wait.call_count, 2)
        sync.assert_called_once()
        self.assertTrue(self.log.exists())

    def test_killpg_error_uses_leader_fallback_and_flushes(self):
        with mock.patch.object(bounded_child.os, 'O_NOFOLLOW', 0, create=True), \
             mock.patch.object(bounded_child.os, 'WNOHANG', 1, create=True), \
             mock.patch.object(bounded_child.signal, 'SIGKILL', 9, create=True), \
             mock.patch.object(bounded_child.os, 'wait4', side_effect=[RuntimeError('wait failed'), (42, 9, self.usage)], create=True) as wait, \
             mock.patch.object(bounded_child.os, 'killpg', side_effect=PermissionError(), create=True), \
             mock.patch.object(bounded_child.os, 'kill', create=True) as kill, \
             mock.patch.object(bounded_child.os, 'fsync', wraps=os.fsync) as sync, \
             mock.patch.object(bounded_child.subprocess, 'Popen', return_value=self.child):
            with self.assertRaises(RuntimeError):
                bounded_child.run(['invented'], {}, self.tmp.name, self.log, 1.0, clock=lambda: 0.0)
        kill.assert_called_once_with(42, 9)
        self.assertEqual(wait.call_count, 2)
        sync.assert_called_once()

    def test_leader_exits_during_fallback_and_is_still_reaped(self):
        with mock.patch.object(bounded_child.os, 'O_NOFOLLOW', 0, create=True), \
             mock.patch.object(bounded_child.os, 'WNOHANG', 1, create=True), \
             mock.patch.object(bounded_child.signal, 'SIGKILL', 9, create=True), \
             mock.patch.object(bounded_child.os, 'wait4', side_effect=[(0, 0, None), (42, 0, self.usage)], create=True) as wait, \
             mock.patch.object(bounded_child.os, 'killpg', side_effect=PermissionError(), create=True), \
             mock.patch.object(bounded_child.os, 'kill', side_effect=ProcessLookupError(), create=True), \
             mock.patch.object(bounded_child.os, 'waitstatus_to_exitcode', return_value=0, create=True), \
             mock.patch.object(bounded_child.subprocess, 'Popen', return_value=self.child):
            result = bounded_child.run(['invented'], {}, self.tmp.name, self.log, 1.0,
                                       clock=iter([0.0, 1.1, 1.2]).__next__)
        self.assertEqual(result['outcome'], 'timeout')
        self.assertEqual(wait.call_count, 2)

    def test_existing_log_is_never_replaced(self):
        self.log.write_bytes(b'preserved')
        with mock.patch.object(bounded_child.os, 'O_NOFOLLOW', 0, create=True), \
             mock.patch.object(bounded_child.subprocess, 'Popen') as spawn:
            with self.assertRaises(FileExistsError):
                bounded_child.run(['invented'], {}, self.tmp.name, self.log, 1)
        spawn.assert_not_called()
        self.assertEqual(self.log.read_bytes(), b'preserved')


if __name__ == '__main__':
    unittest.main()
