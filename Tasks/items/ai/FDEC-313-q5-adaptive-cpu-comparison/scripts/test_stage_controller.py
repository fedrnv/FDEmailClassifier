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
import private_records
import unit_properties as properties

NONCE, MANIFEST, INVOCATION, PID = 'a' * 64, 'b' * 64, 'c' * 32, 42


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode('ascii')


class LaunchTests(unittest.TestCase):
    def setUp(self):
        controller.configure('synthetic')
        self.absent = {'LoadState': 'not-found', 'ActiveState': 'inactive', 'SubState': 'dead'}
        self.live = dict(properties.EXPECTED, MainPID=str(PID),
                         ControlGroup='/system.slice/' + controller.UNIT + '.service',
                         InvocationID=INVOCATION)
        self.code = {'synthetic': b'code'}

    def run_launch(self, launch_result, states):
        with mock.patch.object(controller.os.path, 'lexists', return_value=False), \
             mock.patch.object(controller, 'require_prior_stages_quiescent'), \
             mock.patch.object(controller, 'cgroup_state', return_value=lifecycle.CGROUP_ABSENT), \
             mock.patch.object(controller, 'verify_python'), \
             mock.patch.object(controller.secrets, 'token_hex', return_value=NONCE), \
             mock.patch.object(controller, 'show', side_effect=[self.absent, self.absent, *states]), \
             mock.patch.object(controller, 'code', return_value=self.code), \
             mock.patch.object(controller, 'save') as save, \
             mock.patch.object(controller.subprocess, 'run', side_effect=launch_result):
            try:
                controller.launch(MANIFEST, self.code, lifecycle, properties, stage_gate)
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
        controller.configure('synthetic')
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
                controller.finish(MANIFEST, self.code, lifecycle, stage_gate, None)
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


class ProfileTests(unittest.TestCase):
    def setUp(self):
        controller.configure('synthetic')

    def tearDown(self):
        controller.configure('synthetic')

    def test_other_stage_must_be_quiescent(self):
        inactive = {'LoadState': 'not-found', 'ActiveState': 'inactive', 'SubState': 'dead'}
        with mock.patch.object(controller.os.path, 'lexists', return_value=False), \
             mock.patch.object(controller, 'require_prior_stages_quiescent'), \
             mock.patch.object(controller, 'show', return_value=inactive), \
             mock.patch.object(controller, 'cgroup_state', return_value=lifecycle.CGROUP_ABSENT):
            controller.require_other_stage_quiescent(lifecycle)
        with mock.patch.object(controller.os.path, 'lexists', return_value=True):
            with self.assertRaises(RuntimeError):
                controller.require_other_stage_quiescent(lifecycle)
        with mock.patch.object(controller.os.path, 'lexists', return_value=False), \
             mock.patch.object(controller, 'show', return_value=inactive), \
             mock.patch.object(controller, 'cgroup_state', return_value=lifecycle.CGROUP_UNKNOWN):
            with self.assertRaises(RuntimeError):
                controller.require_other_stage_quiescent(lifecycle)

    def test_private_stage_refuses_without_qualified_synthetic_proof(self):
        controller.configure('private')
        with mock.patch.object(controller.os.path, 'lexists', return_value=False), \
             mock.patch.object(controller, 'require_prior_stages_quiescent'), \
             mock.patch.object(controller, 'require_other_stage_quiescent'), \
             mock.patch.object(controller, 'require_synthetic_proof', side_effect=RuntimeError()), \
             mock.patch.object(controller, 'save') as save, \
             mock.patch.object(controller.subprocess, 'run') as run:
            with self.assertRaises(RuntimeError):
                controller.launch(MANIFEST, {}, lifecycle, properties, stage_gate)
        save.assert_not_called()
        run.assert_not_called()
        with self.assertRaises(RuntimeError):
            controller.configure('unrecognized')

    def test_all_prior_units_and_cgroups_must_be_quiescent(self):
        old = 'fdec313-launcher-preflight-v1.service'
        listing = types.SimpleNamespace(returncode=0, stdout=json.dumps([{'unit': old}]))
        terminal = {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited', 'ControlGroup': '', 'InvocationID': INVOCATION,
                    'Result': 'success', 'ExecMainCode': '1', 'ExecMainStatus': '0'}
        def verify(state, group, intents=()):
            with mock.patch.object(controller.Path, 'glob', return_value=iter(intents)), \
                 mock.patch.object(controller.Path, 'iterdir', return_value=iter(())), \
                 mock.patch.object(controller, 'private_directory'), \
                 mock.patch.object(controller, 'systemctl', return_value=listing), \
                 mock.patch.object(controller, 'show', return_value=state), \
                 mock.patch.object(controller, 'cgroup_state', return_value=group):
                controller.require_prior_stages_quiescent(lifecycle)
        verify(terminal, lifecycle.CGROUP_EMPTY)
        for state, group, intents in ((dict(terminal, SubState='running'), lifecycle.CGROUP_EMPTY, ()),
                                      (dict(terminal, ActiveState='failed', SubState='failed', Result='exit-code',
                                            ExecMainStatus='1'), lifecycle.CGROUP_EMPTY, ()),
                                      (terminal, lifecycle.CGROUP_POPULATED, ()),
                                      (terminal, lifecycle.CGROUP_UNKNOWN, ()),
                                      (terminal, lifecycle.CGROUP_EMPTY, ('prior-intent',))):
            with self.assertRaises(RuntimeError):
                verify(state, group, intents)

    def test_only_documented_failure_tuples_are_accepted(self):
        state = {'LoadState': 'loaded', 'ActiveState': 'failed', 'SubState': 'failed', 'ControlGroup': '', 'InvocationID': INVOCATION,
                 'Result': 'exit-code', 'ExecMainCode': '1', 'ExecMainStatus': '1'}
        with mock.patch.object(controller.Path, 'glob', side_effect=lambda *_: iter(())), \
             mock.patch.object(controller.Path, 'iterdir', side_effect=lambda: iter(())), \
             mock.patch.object(controller, 'private_directory'), \
             mock.patch.object(controller, 'show') as show, \
             mock.patch.object(controller, 'cgroup_state', return_value=lifecycle.CGROUP_ABSENT), \
             mock.patch.object(controller, 'systemctl') as systemctl:
            for name in ('fdec313-strict-parser-preflight-v1.service', 'fdec313-strict-integration-v2.service'):
                systemctl.return_value = types.SimpleNamespace(returncode=0, stdout=json.dumps([{'unit': name}]))
                show.return_value = state
                controller.require_prior_stages_quiescent(lifecycle)
                show.return_value = dict(state, ExecMainStatus='2')
                with self.assertRaises(RuntimeError):
                    controller.require_prior_stages_quiescent(lifecycle)
                show.return_value = dict(state, Result='timeout')
                with self.assertRaises(RuntimeError):
                    controller.require_prior_stages_quiescent(lifecycle)

    def test_denial_failure_requires_exact_invocation_and_retained_log(self):
        name = 'fdec313-technical-denial-v1.service'
        state = {'LoadState': 'loaded', 'ActiveState': 'failed', 'SubState': 'failed', 'ControlGroup': '',
                 'Result': 'exit-code', 'ExecMainCode': '1', 'ExecMainStatus': '1',
                 'InvocationID': 'ee7b9c1366f740fdbf77eba89934fccb'}
        listing = types.SimpleNamespace(returncode=0, stdout=json.dumps([{'unit': name}]))
        digest = types.SimpleNamespace(hexdigest=lambda: '5065f3b56ac42e581a630fd3ca6150252a7b0f49f980b6d94f5a572ab08364fb')
        with mock.patch.object(controller.Path, 'glob', side_effect=lambda *_: iter(())), \
             mock.patch.object(controller.Path, 'iterdir', side_effect=lambda: iter(())), \
             mock.patch.object(controller, 'private_directory'), \
             mock.patch.object(controller, 'show', return_value=state), \
             mock.patch.object(controller, 'systemctl', return_value=listing), \
             mock.patch.object(controller, 'cgroup_state', return_value=lifecycle.CGROUP_ABSENT), \
             mock.patch.object(controller, 'read_private', return_value=b'invented log'), \
             mock.patch.object(controller.hashlib, 'sha256', return_value=digest):
            controller.require_prior_stages_quiescent(lifecycle)
            state['InvocationID'] = 'f' * 32
            with self.assertRaises(RuntimeError):
                controller.require_prior_stages_quiescent(lifecycle)
            state['InvocationID'] = 'ee7b9c1366f740fdbf77eba89934fccb'
            digest.hexdigest = lambda: 'f' * 64
            with self.assertRaises(RuntimeError):
                controller.require_prior_stages_quiescent(lifecycle)

    def test_private_stage_requires_synthetic_proof_for_same_manifest(self):
        unit, artifact_path = controller.PROFILES['synthetic']
        gate = {'schema': 'fdec313-stage-gate/v1', 'unit': unit, 'pid': PID,
                'nonce': NONCE, 'manifest': MANIFEST, 'invocation': INVOCATION}
        artifact = {'schema': 'fdec313-launcher-probe/v1', 'phase': 'complete',
                    'unit': unit, 'pid': PID, 'nonce': NONCE, 'manifest': MANIFEST, 'invocation': INVOCATION}
        terminal = {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited',
                    'Result': 'success', 'ExecMainCode': '1', 'ExecMainStatus': '0',
                    'ControlGroup': '', 'InvocationID': INVOCATION}
        proof = {'schema': 'fdec313-stage-terminal/v1', 'unit': unit, 'phase': 'complete',
                 'manifest': MANIFEST, 'nonce': NONCE, 'invocation': INVOCATION,
                 'artifact_sha256': hashlib.sha256(encoded(artifact)).hexdigest(),
                 'gate_sha256': hashlib.sha256(encoded(gate)).hexdigest(),
                 'terminal_state': terminal, 'cgroup_state': lifecycle.CGROUP_EMPTY}
        files = {controller.ROOT / (unit + '-gate.json'): encoded(gate), artifact_path: encoded(artifact),
                 controller.ROOT / (unit + '-terminal.json'): encoded(proof)}
        with mock.patch.object(controller, 'read_private', side_effect=lambda path: files[path]):
            controller.require_synthetic_proof(MANIFEST, lifecycle, stage_gate)
            with self.assertRaises(ValueError):
                controller.require_synthetic_proof('d' * 64, lifecycle, stage_gate)
            proof['terminal_state']['ExecMainStatus'] = '1'
            files[controller.ROOT / (unit + '-terminal.json')] = encoded(proof)
            with self.assertRaises(RuntimeError):
                controller.require_synthetic_proof(MANIFEST, lifecycle, stage_gate)

    def test_private_reconciliation_rejects_modified_preparation(self):
        controller.configure('private')
        destination = controller.ROOT / 'private-prepared-v1'
        guard, corpus = b'invented guard', b'invented corpus'
        source = {'corpus_sha256': hashlib.sha256(corpus).hexdigest()}
        preparation = encoded({'schema': 'fdec313-private-preparation/v1', 'phase': 'complete',
                               'inputs': source, 'guard_sha256': hashlib.sha256(guard).hexdigest(),
                               'corpus_sha256': hashlib.sha256(corpus).hexdigest()})
        intent = {'schema': 'fdec313-stage-intent/v1', 'unit': controller.UNIT,
                  'manifest': MANIFEST, 'nonce': NONCE}
        gate = {'schema': 'fdec313-stage-gate/v1', 'unit': controller.UNIT, 'pid': PID,
                'nonce': NONCE, 'manifest': MANIFEST, 'invocation': INVOCATION}
        receipt = {'schema': 'fdec313-private-stage-completion/v1', 'phase': 'complete',
                   'unit': controller.UNIT, 'pid': PID, 'nonce': NONCE, 'manifest': MANIFEST,
                   'invocation': INVOCATION, 'preparation_sha256': hashlib.sha256(preparation).hexdigest()}
        files = {controller.INTENT: encoded(intent), controller.GATE: encoded(gate),
                 controller.ARTIFACT: encoded(receipt), destination / 'preparation.json': preparation,
                 destination / 'guard-list.txt': guard, destination / 'corpus.json': corpus}
        success = {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited',
                   'Result': 'success', 'ExecMainCode': '1', 'ExecMainStatus': '0',
                   'ControlGroup': '', 'InvocationID': INVOCATION}
        with mock.patch.object(controller, 'show', return_value=success), \
             mock.patch.object(controller, 'cgroup_state', return_value=lifecycle.CGROUP_EMPTY), \
             mock.patch.object(controller.os.path, 'lexists', side_effect=lambda path: path in files), \
             mock.patch.object(controller, 'read_private', side_effect=lambda path: files[path]), \
             mock.patch.object(controller, 'private_directory'), \
             mock.patch.object(controller, 'code', return_value={}), \
             mock.patch.object(controller, 'save') as save, \
             mock.patch.object(controller, 'systemctl', return_value=types.SimpleNamespace(returncode=0)), \
             mock.patch.object(controller.Path, 'unlink'), \
             mock.patch.object(controller.os, 'O_DIRECTORY', 0, create=True), \
             mock.patch.object(controller.os, 'O_NOFOLLOW', 0, create=True), \
             mock.patch.object(controller.os, 'open', return_value=9), \
             mock.patch.object(controller.os, 'fsync'), mock.patch.object(controller.os, 'close'):
            controller.finish(MANIFEST, {}, lifecycle, stage_gate, private_records)
            self.assertEqual(save.call_args.args[1]['preparation_sha256'], receipt['preparation_sha256'])
            files[destination / 'guard-list.txt'] = b'changed'
            save.reset_mock()
            with self.assertRaises(ValueError):
                controller.finish(MANIFEST, {}, lifecycle, stage_gate, private_records)
            save.assert_not_called()

    def test_build_reconciliation_checks_artifact_hashes_before_proof(self):
        controller.configure('build')
        intent = {'schema': 'fdec313-stage-intent/v1', 'unit': controller.UNIT,
                  'manifest': MANIFEST, 'nonce': NONCE}
        gate = {'schema': 'fdec313-stage-gate/v1', 'unit': controller.UNIT, 'pid': PID,
                'nonce': NONCE, 'manifest': MANIFEST, 'invocation': INVOCATION}
        receipt_data = encoded({'invented': 'receipt'})
        build_data = b'invented build'
        files = {controller.INTENT: encoded(intent), controller.GATE: encoded(gate), controller.ARTIFACT: receipt_data,
                 controller.ROOT / 'private-build-v1' / 'build.json': build_data}
        state = {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited',
                 'Result': 'success', 'ExecMainCode': '1', 'ExecMainStatus': '0',
                 'ControlGroup': '', 'InvocationID': INVOCATION}
        build_module = types.SimpleNamespace(verify=mock.Mock(return_value={
            'receipt_sha256': hashlib.sha256(receipt_data).hexdigest(),
            'build_sha256': hashlib.sha256(build_data).hexdigest(),
            'artifacts': [('/invented/artifact', 'd' * 64)], 'system_tools': {}}))
        with mock.patch.object(controller, 'show', return_value=state), \
             mock.patch.object(controller, 'cgroup_state', return_value=lifecycle.CGROUP_EMPTY), \
             mock.patch.object(controller.os.path, 'lexists', side_effect=lambda path: path in files), \
             mock.patch.object(controller, 'read_private', side_effect=lambda path: files[path]), \
             mock.patch.object(controller, 'private_directory'), \
             mock.patch.object(controller, 'build_expected_inputs', return_value={'invented': True}), \
             mock.patch.object(controller, 'sha_file', return_value='f' * 64), \
             mock.patch.object(controller, 'code', return_value={}), \
             mock.patch.object(controller, 'save') as save, \
             mock.patch.object(controller, 'systemctl') as stop:
            with self.assertRaises(RuntimeError):
                controller.finish(MANIFEST, {}, lifecycle, stage_gate, private_records, build_module)
        save.assert_not_called()
        stop.assert_not_called()

    def test_build_reconciliation_binds_expected_inputs_and_build_proof(self):
        controller.configure('build')
        intent = {'schema': 'fdec313-stage-intent/v1', 'unit': controller.UNIT,
                  'manifest': MANIFEST, 'nonce': NONCE}
        gate = {'schema': 'fdec313-stage-gate/v1', 'unit': controller.UNIT, 'pid': PID,
                'nonce': NONCE, 'manifest': MANIFEST, 'invocation': INVOCATION}
        receipt_data, build_data = encoded({'invented': 'receipt'}), b'invented build'
        files = {controller.INTENT: encoded(intent), controller.GATE: encoded(gate), controller.ARTIFACT: receipt_data,
                 controller.ROOT / 'private-build-v1' / 'build.json': build_data}
        state = {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited',
                 'Result': 'success', 'ExecMainCode': '1', 'ExecMainStatus': '0',
                 'ControlGroup': '', 'InvocationID': INVOCATION}
        build_module = types.SimpleNamespace(verify=mock.Mock(return_value={
            'receipt_sha256': hashlib.sha256(receipt_data).hexdigest(),
            'build_sha256': hashlib.sha256(build_data).hexdigest(),
            'artifacts': [('/invented/artifact', 'd' * 64)], 'system_tools': {}}))
        with mock.patch.object(controller, 'show', return_value=state), \
             mock.patch.object(controller, 'cgroup_state', return_value=lifecycle.CGROUP_EMPTY), \
             mock.patch.object(controller.os.path, 'lexists', side_effect=lambda path: path in files), \
             mock.patch.object(controller, 'read_private', side_effect=lambda path: files[path]), \
             mock.patch.object(controller, 'private_directory'), \
             mock.patch.object(controller, 'build_expected_inputs', return_value={'invented': True}), \
             mock.patch.object(controller, 'sha_file', return_value='d' * 64), \
             mock.patch.object(controller, 'code', return_value={}), \
             mock.patch.object(controller, 'save') as save, \
             mock.patch.object(controller, 'systemctl', return_value=types.SimpleNamespace(returncode=0)) as stop, \
             mock.patch.object(controller.Path, 'unlink') as unlink, \
             mock.patch.object(controller.os, 'O_DIRECTORY', 0, create=True), \
             mock.patch.object(controller.os, 'O_NOFOLLOW', 0, create=True), \
             mock.patch.object(controller.os, 'open', return_value=9), \
             mock.patch.object(controller.os, 'fsync'), mock.patch.object(controller.os, 'close'):
            controller.finish(MANIFEST, {}, lifecycle, stage_gate, private_records, build_module)
        self.assertEqual(build_module.verify.call_args.args[-1], {'invented': True})
        self.assertEqual(save.call_args.args[1]['build_sha256'], hashlib.sha256(build_data).hexdigest())
        stop.assert_called_once()
        unlink.assert_called_once()


if __name__ == '__main__':
    unittest.main()
