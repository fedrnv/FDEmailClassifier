#!/usr/bin/env python3
"""Synthetic controls for the recount launcher's pinned inventory."""
import ast
import hashlib
import json
import sys
import types
import unittest
from unittest import mock

try:
    import fcntl  # noqa: F401
except ImportError:
    sys.modules['fcntl'] = types.ModuleType('fcntl')
import recount_controller


class RecountControllerTests(unittest.TestCase):
    def setUp(self):
        cases = recount_controller.cases
        base = recount_controller.base
        self.saved_cases = {key: getattr(cases, key) for key in ('CODE', 'FILES', 'PROFILES', 'MODES')}
        self.saved_base = {key: getattr(base, key) for key in
                           ('CODE', 'FILES', 'PROFILES', 'MODE', 'UNIT', 'ARTIFACT', 'INTENT', 'GATE', 'PROOF', 'BOOTSTRAP')}

    def tearDown(self):
        for key, value in self.saved_cases.items():
            setattr(recount_controller.cases, key, value)
        for key, value in self.saved_base.items():
            setattr(recount_controller.base, key, value)

    def test_bootstrap_exact_inventory_and_service(self):
        for mode in ('synthetic', 'recount'):
            recount_controller.configure(mode)
            source = recount_controller.base.BOOTSTRAP
            names = next(node for node in ast.parse(source).body
                         if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'names'
                                                                 for target in node.targets))
            self.assertEqual(ast.literal_eval(names.value), recount_controller.FILES)
            self.assertIn('import recount_service', source)
            self.assertIn("code=root/'recount-launcher-code-v2'", source)
            self.assertNotIn('import case_service', source)
            compile(source, '<recount-bootstrap>', 'exec')

    def test_prior_live_units_must_be_stopped(self):
        inactive = {'LoadState': 'not-found', 'ActiveState': 'inactive', 'SubState': 'dead', 'ControlGroup': ''}
        with mock.patch.object(recount_controller.os.path, 'lexists', return_value=False), \
             mock.patch.object(recount_controller.base, 'show', return_value=inactive), \
             mock.patch.object(recount_controller.base, 'cgroup_state', return_value='absent'), \
             mock.patch.object(recount_controller.cases, 'verified_case') as verify:
            recount_controller.verify_prior_cases()
            self.assertEqual(verify.call_count, 5)
        with mock.patch.object(recount_controller.os.path, 'lexists', return_value=False), \
             mock.patch.object(recount_controller.base, 'show', return_value=dict(inactive, ActiveState='active')):
            with self.assertRaises(RuntimeError):
                recount_controller.verify_prior_cases()

    def test_failed_stage_keeps_intent_and_records_uncertainty(self):
        recount_controller.configure('recount')
        manifest, nonce = 'a' * 64, 'b' * 64
        intent = {'schema': 'fdec313-stage-intent/v1', 'unit': recount_controller.base.UNIT,
                  'manifest': manifest, 'nonce': nonce}
        failed = {'LoadState': 'loaded', 'ActiveState': 'failed', 'SubState': 'failed',
                  'Result': 'exit-code', 'ExecMainCode': '1', 'ExecMainStatus': '1',
                  'ControlGroup': '', 'InvocationID': 'c' * 32}
        with mock.patch.object(recount_controller.base, 'read_private', return_value=json.dumps(intent).encode()), \
             mock.patch.object(recount_controller.base, 'show', return_value=failed), \
             mock.patch.object(recount_controller.base, 'cgroup_state', return_value='absent'), \
             mock.patch.object(recount_controller.os.path, 'lexists', return_value=False), \
             mock.patch.object(recount_controller.base, 'save') as save, \
             mock.patch.object(recount_controller.base, 'systemctl') as systemctl:
            with self.assertRaises(RuntimeError):
                recount_controller.finish(manifest, {})
            self.assertEqual(save.call_args.args[1]['phase'], 'partial-or-unknown')
            systemctl.assert_not_called()

    def test_missing_receipt_cannot_be_reconciled(self):
        recount_controller.configure('recount')
        base = recount_controller.base
        manifest, nonce, invocation = 'a' * 64, 'b' * 64, 'c' * 32
        intent = {'schema': 'fdec313-stage-intent/v1', 'unit': base.UNIT, 'manifest': manifest, 'nonce': nonce}
        gate = {'schema': 'fdec313-stage-gate/v1', 'unit': base.UNIT, 'pid': 12, 'nonce': nonce,
                'manifest': manifest, 'invocation': invocation}
        succeeded = {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited',
                     'Result': 'success', 'ExecMainCode': '1', 'ExecMainStatus': '0',
                     'ControlGroup': '', 'InvocationID': invocation}
        def read(path):
            if path == base.INTENT:
                return json.dumps(intent).encode()
            if path == base.GATE:
                return json.dumps(gate).encode()
            raise FileNotFoundError('missing receipt')
        with mock.patch.object(base, 'read_private', side_effect=read), \
             mock.patch.object(base, 'show', return_value=succeeded), \
             mock.patch.object(base, 'cgroup_state', return_value='absent'), \
             mock.patch.object(recount_controller, 'verify_prior_cases'), \
             mock.patch.object(base, 'save') as save, mock.patch.object(base, 'systemctl') as systemctl:
            with self.assertRaises(FileNotFoundError):
                recount_controller.finish(manifest, {})
            save.assert_not_called()
            systemctl.assert_not_called()

    def test_foreign_live_invocation_cannot_be_reconciled(self):
        recount_controller.configure('recount')
        base = recount_controller.base
        manifest, nonce, invocation = 'a' * 64, 'b' * 64, 'c' * 32
        intent = {'schema': 'fdec313-stage-intent/v1', 'unit': base.UNIT, 'manifest': manifest, 'nonce': nonce}
        gate = {'schema': 'fdec313-stage-gate/v1', 'unit': base.UNIT, 'pid': 12, 'nonce': nonce,
                'manifest': manifest, 'invocation': invocation}
        evidence = {'schema': 'fdec313-private-recount/v1', 'phase': 'complete', 'unit': base.UNIT,
                    'pid': 12, 'nonce': nonce, 'manifest': manifest, 'invocation': invocation,
                    'case_manifest': recount_controller.recount_driver.CASE_MANIFEST,
                    'private_aggregate': {}, 'independent_aggregate': {},
                    'public_candidate': {}, 'independent_public': {},
                    'parser_files': recount_controller.strict_parser.FILES}
        evidence_data = json.dumps(evidence).encode()
        receipt = {'schema': 'fdec313-recount-completion/v1', 'phase': 'complete', 'unit': base.UNIT,
                   'pid': 12, 'nonce': nonce, 'manifest': manifest, 'invocation': invocation,
                   'recount_sha256': hashlib.sha256(evidence_data).hexdigest()}
        files = {base.INTENT: json.dumps(intent).encode(), base.GATE: json.dumps(gate).encode(),
                 base.ARTIFACT: json.dumps(receipt).encode(), base.ARTIFACT.parent / 'recount.json': evidence_data}
        foreign = {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited',
                   'Result': 'success', 'ExecMainCode': '1', 'ExecMainStatus': '0',
                   'ControlGroup': '', 'InvocationID': 'd' * 32}
        with mock.patch.object(base, 'read_private', side_effect=lambda path: files[path]), \
             mock.patch.object(base, 'show', return_value=foreign), \
             mock.patch.object(base, 'cgroup_state', return_value='absent'), \
             mock.patch.object(base, 'sha_file', side_effect=lambda path: recount_controller.strict_parser.FILES[path.name]), \
             mock.patch.object(base, 'code', return_value={}), \
             mock.patch.object(recount_controller.case_aggregate, 'public_summary', return_value={}), \
             mock.patch.object(recount_controller, 'verify_prior_cases'), \
             mock.patch.object(recount_controller.os.path, 'lexists', return_value=False), \
             mock.patch.object(base, 'save') as save, mock.patch.object(base, 'systemctl') as systemctl:
            with self.assertRaises(RuntimeError):
                recount_controller.finish(manifest, {})
            save.assert_not_called()
            systemctl.assert_not_called()


if __name__ == '__main__':
    unittest.main()
