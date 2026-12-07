#!/usr/bin/env python3
"""Synthetic tests for launch uncertainty and crash reconciliation."""
import hashlib
import json
import subprocess
import types
import unittest
from unittest import mock
import stage_controller as controller
import stage_gate
import stage_lifecycle as lifecycle
import unit_properties as properties

NONCE, MANIFEST, INVOCATION, PID = 'a' * 64, 'b' * 64, 'c' * 32, 42


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode('ascii')


class LaunchTests(unittest.TestCase):
    def setUp(self):
        self.absent = {'LoadState': 'not-found', 'ActiveState': 'inactive', 'SubState': 'dead'}
        self.live = dict(properties.EXPECTED, MainPID=str(PID),
                         ControlGroup='/system.slice/' + controller.UNIT + '.service',
                         InvocationID=INVOCATION)
        self.code = {'synthetic': b'code'}

    def run_launch(self, launch_result, states):
        with mock.patch.object(controller.os.path, 'lexists', return_value=False), \
             mock.patch.object(controller, 'cgroup_state', return_value=lifecycle.CGROUP_ABSENT), \
             mock.patch.object(controller, 'verify_python'), \
             mock.patch.object(controller.secrets, 'token_hex', return_value=NONCE), \
             mock.patch.object(controller, 'show', side_effect=states), \
             mock.patch.object(controller, 'code', return_value=self.code), \
             mock.patch.object(controller, 'save') as save, \
             mock.patch.object(controller.subprocess, 'run', side_effect=launch_result):
            try:
                controller.launch(MANIFEST, self.code, lifecycle, properties)
            except (RuntimeError, ValueError, subprocess.TimeoutExpired):
                pass
        return save.call_args_list

    def test_gate_requires_exact_live_properties_and_identity(self):
        result = types.SimpleNamespace(returncode=0)
        saved = self.run_launch([result], [self.absent, self.live, self.live, self.live])
        self.assertEqual(len(saved), 2)
        self.assertEqual(saved[0].args[0], controller.INTENT)
        self.assertEqual(saved[1].args[0], controller.GATE)
        self.assertEqual(saved[1].args[1]['invocation'], INVOCATION)
        bad = dict(self.live, PrivateNetwork='no')
        self.assertEqual(len(self.run_launch([result], [self.absent, bad])), 1)
        restarted = dict(self.live, InvocationID='d' * 32)
        self.assertEqual(len(self.run_launch([result], [self.absent, self.live, restarted])), 1)
        self.assertEqual(len(self.run_launch([result], [self.absent, self.live, self.live, restarted])), 1)
        stopped = dict(self.absent, LoadState='loaded')
        self.assertEqual(len(self.run_launch([result], [stopped])), 0)

    def test_failed_or_uncertain_launch_retains_intent_without_gate(self):
        for result in (types.SimpleNamespace(returncode=1), subprocess.TimeoutExpired('systemd-run', 30)):
            self.assertEqual(len(self.run_launch([result], [self.absent])), 1)


class FinishTests(unittest.TestCase):
    def setUp(self):
        self.intent = {'schema': 'fdec313-stage-intent/v1', 'unit': controller.UNIT,
                       'manifest': MANIFEST, 'nonce': NONCE}
        self.gate = {'schema': 'fdec313-stage-gate/v1', 'unit': controller.UNIT,
                     'pid': PID, 'nonce': NONCE, 'manifest': MANIFEST, 'invocation': INVOCATION}
        self.artifact = {'schema': 'fdec313-launcher-probe/v1', 'phase': 'complete',
                         'unit': controller.UNIT, 'pid': PID, 'nonce': NONCE,
                         'manifest': MANIFEST, 'invocation': INVOCATION}
        self.success = {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited',
                        'Result': 'success', 'ExecMainCode': '1', 'ExecMainStatus': '0',
                        'ControlGroup': '', 'InvocationID': INVOCATION}
        self.proof = {'schema': 'fdec313-stage-terminal/v1', 'unit': controller.UNIT,
                      'phase': 'complete', 'manifest': MANIFEST, 'nonce': NONCE,
                      'invocation': INVOCATION, 'artifact_sha256': hashlib.sha256(encoded(self.artifact)).hexdigest(),
                      'gate_sha256': hashlib.sha256(encoded(self.gate)).hexdigest(),
                      'terminal_state': self.success, 'cgroup_state': lifecycle.CGROUP_EMPTY}
        self.absent = dict(self.success, LoadState='not-found', ActiveState='inactive', SubState='dead', InvocationID='')
        self.code = {'synthetic': b'code'}

    def exercise(self, state, files, group=lifecycle.CGROUP_EMPTY):
        objects = {controller.INTENT: self.intent, controller.GATE: self.gate,
                   controller.ARTIFACT: self.artifact, controller.PROOF: self.proof}
        def exists(path):
            return path in files
        def read(path):
            return encoded(objects[path])
        with mock.patch.object(controller, 'show', return_value=state), \
             mock.patch.object(controller, 'cgroup_state', return_value=group), \
             mock.patch.object(controller.os.path, 'lexists', side_effect=exists), \
             mock.patch.object(controller, 'read_private', side_effect=read), \
             mock.patch.object(controller, 'code', return_value=self.code), \
             mock.patch.object(controller, 'save') as save, \
             mock.patch.object(controller, 'systemctl', return_value=types.SimpleNamespace(returncode=0)) as systemctl, \
             mock.patch.object(controller.Path, 'unlink') as unlink, \
             mock.patch.object(controller.os, 'O_DIRECTORY', 0, create=True), \
             mock.patch.object(controller.os, 'O_NOFOLLOW', 0, create=True), \
             mock.patch.object(controller.os, 'open', return_value=9), \
             mock.patch.object(controller.os, 'fsync'), mock.patch.object(controller.os, 'close'):
            try:
                controller.finish(MANIFEST, self.code, lifecycle, stage_gate)
                succeeded = True
            except (RuntimeError, ValueError):
                succeeded = False
        return succeeded, save.call_count, systemctl.call_count, unlink.call_count

    def test_success_and_recovery_after_stop(self):
        self.assertEqual(self.exercise(self.success, {controller.INTENT, controller.GATE, controller.ARTIFACT}), (True, 1, 1, 1))
        self.assertEqual(self.exercise(self.absent, {controller.INTENT, controller.GATE, controller.ARTIFACT, controller.PROOF}, lifecycle.CGROUP_ABSENT), (True, 0, 0, 1))

    def test_missing_unit_or_unverified_artifact_remain_uncertain(self):
        self.assertEqual(self.exercise(self.absent, {controller.INTENT}, lifecycle.CGROUP_ABSENT), (False, 0, 0, 0))
        self.assertEqual(self.exercise(self.success, {controller.INTENT, controller.GATE}, lifecycle.CGROUP_EMPTY), (False, 0, 0, 0))
        self.assertEqual(self.exercise(self.success, {controller.INTENT, controller.GATE, controller.ARTIFACT}, lifecycle.CGROUP_UNKNOWN), (False, 0, 0, 0))


if __name__ == '__main__':
    unittest.main()
