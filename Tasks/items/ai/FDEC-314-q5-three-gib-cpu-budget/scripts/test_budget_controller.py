#!/usr/bin/env python3
"""Synthetic controls for live-unit attestation and interrupted recovery."""
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest import mock
import budget_control as control
import budget_controller as subject


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode('ascii')


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.manifest, self.nonce, self.invocation = 'a' * 64, 'b' * 64, 'c' * 32
        self.unit, self.intent, self.gate, self.proof, self.artifact = subject.paths('preflight')
        self.intent_data = encoded({'schema': 'fdec314-intent/v1', 'unit': self.unit, 'mode': 'preflight',
                                    'manifest': self.manifest, 'nonce': self.nonce})
        self.gate_data = encoded({'schema': 'fdec314-gate/v1', 'unit': self.unit, 'pid': 123,
                                  'nonce': self.nonce, 'manifest': self.manifest, 'invocation': self.invocation})
        self.success = {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited',
                        'Result': 'success', 'ExecMainCode': '1', 'ExecMainStatus': '0',
                        'ControlGroup': '', 'InvocationID': self.invocation, 'MemoryPeak': '12345'}

    def test_terminal_requires_matching_successful_invocation(self):
        self.assertTrue(subject.terminal_valid(self.success, self.unit, self.invocation))
        for key, value in (('InvocationID', 'd' * 32), ('MemoryPeak', '[not set]'), ('Result', 'oom-kill')):
            self.assertFalse(subject.terminal_valid(dict(self.success, **{key: value}), self.unit, self.invocation))

    def test_live_launch_binds_three_gib_and_gate(self):
        live = dict(control.LIVE_PROPERTIES, RuntimeMaxUSec='30min', MainPID='123',
                    ControlGroup='/system.slice/' + self.unit + '.service', InvocationID=self.invocation)
        absent = {'LoadState': 'not-found', 'ActiveState': 'inactive', 'SubState': 'dead'}
        with mock.patch.object(subject.os.path, 'lexists', return_value=False), \
             mock.patch.object(subject, 'prior_quiescent'), mock.patch.object(subject, 'no_other_unit'), \
             mock.patch.object(subject, 'show', side_effect=[absent, live, live, live]), \
             mock.patch.object(subject, 'cgroup', return_value='absent'), \
             mock.patch.object(subject, 'verify_python'), mock.patch.object(subject, 'host_capacity'), \
             mock.patch.object(subject.secrets, 'token_hex', return_value=self.nonce), \
             mock.patch.object(subject, 'code', return_value={}), \
             mock.patch.object(subject.subprocess, 'run', return_value=SimpleNamespace(returncode=0)) as run, \
             mock.patch.object(subject, 'save') as save:
            subject.start('preflight', self.manifest, {}, control, None, None)
        args = run.call_args.args[0]
        self.assertIn('--property=MemoryMax=3221225472', args)
        self.assertIn('--property=MemorySwapMax=0', args)
        self.assertIn('--property=PrivateNetwork=yes', args)
        self.assertIn('--property=LimitCORE=0', args)
        self.assertEqual(save.call_args_list[1].args[1]['invocation'], self.invocation)

    def test_oom_preserves_intent_and_marks_postcheck_unknown(self):
        failure = dict(self.success, ActiveState='failed', SubState='failed', Result='oom-kill',
                       ExecMainCode='2', ExecMainStatus='9')
        data = {self.intent: self.intent_data, self.gate: self.gate_data}
        def exists(path):
            return path == self.gate
        with mock.patch.object(subject, 'read', side_effect=lambda path: data[path]), \
             mock.patch.object(subject, 'show', return_value=failure), \
             mock.patch.object(subject, 'cgroup', return_value='absent'), \
             mock.patch.object(subject.os.path, 'lexists', side_effect=exists), \
             mock.patch.object(subject, 'save') as save, mock.patch.object(subject, 'systemctl') as systemctl, \
             mock.patch.object(Path, 'unlink') as unlink:
            with self.assertRaises(RuntimeError):
                subject.finish('preflight', self.manifest, {}, control, None, None)
        saved = save.call_args.args[1]
        self.assertEqual(saved['phase'], 'partial-or-unknown')
        self.assertFalse(saved['postcheck_verified'])
        self.assertEqual(saved['terminal_state']['Result'], 'oom-kill')
        systemctl.assert_not_called()
        unlink.assert_not_called()

    def test_missing_gate_never_fabricates_result(self):
        with mock.patch.object(subject, 'read', return_value=self.intent_data), \
             mock.patch.object(subject, 'show', return_value=self.success), \
             mock.patch.object(subject, 'cgroup', return_value='absent'), \
             mock.patch.object(subject.os.path, 'lexists', return_value=False), \
             mock.patch.object(subject, 'save') as save, mock.patch.object(subject, 'systemctl') as systemctl:
            with self.assertRaises(RuntimeError):
                subject.finish('preflight', self.manifest, {}, control, None, None)
            save.assert_not_called()
            systemctl.assert_not_called()

    def test_recovery_after_saved_proof_and_stopped_unit_clears_only_intent(self):
        artifact_data = b'{"synthetic":true}'
        summary = {'worker_outcome': 'preflight'}
        common = {'schema': 'fdec314-terminal/v1', 'phase': 'complete', 'unit': self.unit, 'mode': 'preflight',
                  'manifest': self.manifest, 'nonce': self.nonce, 'invocation': self.invocation,
                  'gate_sha256': hashlib.sha256(self.gate_data).hexdigest(),
                  'artifact_sha256': hashlib.sha256(artifact_data).hexdigest(), 'summary': summary}
        proof_data = encoded(dict(common, terminal_state=self.success, cgroup_state='absent'))
        data = {self.intent: self.intent_data, self.gate: self.gate_data, self.proof: proof_data,
                self.artifact: artifact_data}
        absent = {'LoadState': 'not-found', 'ActiveState': 'inactive', 'SubState': 'dead',
                  'Result': 'success', 'ExecMainCode': '0', 'ExecMainStatus': '0',
                  'ControlGroup': '', 'InvocationID': '', 'MemoryPeak': '[not set]'}
        with mock.patch.object(subject, 'read', side_effect=lambda path: data[path]), \
             mock.patch.object(subject, 'show', return_value=absent), \
             mock.patch.object(subject, 'cgroup', return_value='absent'), \
             mock.patch.object(subject.os.path, 'lexists', side_effect=lambda path: path in (self.gate, self.proof)), \
             mock.patch.object(subject, 'verify_artifact', return_value=summary), \
             mock.patch.object(subject, 'prior_quiescent'), mock.patch.object(subject, 'code', return_value={}), \
             mock.patch.object(subject, 'systemctl') as systemctl, mock.patch.object(Path, 'unlink') as unlink, \
             mock.patch.object(subject.os, 'open', return_value=7), mock.patch.object(subject.os, 'fsync'), \
             mock.patch.object(subject.os, 'O_DIRECTORY', 0, create=True), \
             mock.patch.object(subject.os, 'O_NOFOLLOW', 0, create=True), \
             mock.patch.object(subject.os, 'close'):
            subject.finish('preflight', self.manifest, {}, control, None, None)
        unlink.assert_called_once()
        systemctl.assert_not_called()


if __name__ == '__main__':
    unittest.main()
