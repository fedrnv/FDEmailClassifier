#!/usr/bin/env python3
"""Synthetic checks for comparison input and build binding."""
import hashlib
import json
import unittest
from unittest import mock
import case_inputs


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode('ascii')


class CaseInputsTests(unittest.TestCase):
    def setUp(self):
        self.pin = encoded({'schema': 'fdec313-private-build-pin/v1',
                            'manifest': case_inputs.build_terminal_binding.MANIFEST, 'terminal_sha256': 'a' * 64})
        native, registry = {'config': 'invented'}, {'registry': 'invented'}
        self.build = encoded({'builds': {'default': {'binary': '/invented/default', 'native': native, 'registry': registry},
                                         'private': {'binary': '/invented/private', 'native': native, 'registry': registry}}})
        self.files = {case_inputs.PIN: self.pin, case_inputs.ROOT / (case_inputs.UNIT + '-gate.json'): b'gate',
                      case_inputs.WORK / 'stage-completion.json': b'receipt', case_inputs.WORK / 'build.json': self.build,
                      case_inputs.ROOT / (case_inputs.UNIT + '-terminal.json'): b'terminal'}
        self.binding = {'artifacts': [('/invented/artifact', 'b' * 64)], 'system_tools': {'invented': True}}
        self.inputs = {'state': {'source': 'invented'}, 'guard_sha256': hashlib.sha256(b'guard').hexdigest(),
                       'source': {'files': 1}}

    def test_exact_inputs_and_artifacts_are_rechecked(self):
        with mock.patch.object(case_inputs.private_prepare, 'private_directory'), \
             mock.patch.object(case_inputs.protected_inputs, 'read_private', side_effect=lambda path: self.files[path]), \
             mock.patch.object(case_inputs.build_inputs, 'verify', return_value=self.inputs), \
             mock.patch.object(case_inputs.protected_inputs, 'verify', return_value={'source': 'invented'}), \
             mock.patch.object(case_inputs.private_prepare, 'expected_guard', return_value=b'guard'), \
             mock.patch.object(case_inputs.build_inputs.source_identity, 'verify_candidate', return_value={'files': 1}), \
             mock.patch.object(case_inputs.build_terminal_binding, 'verify', return_value=self.binding) as binding, \
             mock.patch.object(case_inputs.private_build, 'sha', return_value='b' * 64), \
             mock.patch.object(case_inputs.private_build, 'check_tools', return_value={'invented': True}), \
             mock.patch.object(case_inputs.private_build, 'read_source', return_value=b'lock'), \
             mock.patch.object(case_inputs.private_build, 'configuration', return_value={'config': 'invented'}), \
             mock.patch.object(case_inputs.offline_registry, 'verify_staged', return_value={'registry': 'invented'}):
            result = case_inputs.verify()
        self.assertEqual(result['private_binary'], '/invented/private')
        self.assertEqual(binding.call_args.args[-2:], (self.inputs, 'a' * 64))

    def test_artifact_mismatch_is_rejected(self):
        with mock.patch.object(case_inputs.private_prepare, 'private_directory'), \
             mock.patch.object(case_inputs.protected_inputs, 'read_private', side_effect=lambda path: self.files[path]), \
             mock.patch.object(case_inputs.build_inputs, 'verify', return_value={}), \
             mock.patch.object(case_inputs.build_terminal_binding, 'verify', return_value=self.binding), \
             mock.patch.object(case_inputs.private_build, 'sha', return_value='f' * 64):
            with self.assertRaises(RuntimeError):
                case_inputs.verify()

    def test_late_provenance_guard_source_tools_and_artifact_changes_are_rejected(self):
        failures = ('state', 'guard', 'source', 'tools', 'artifact')
        for failure in failures:
            state = {'changed': True} if failure == 'state' else self.inputs['state']
            guard = b'changed' if failure == 'guard' else b'guard'
            source = {'changed': True} if failure == 'source' else self.inputs['source']
            tools = [{'invented': True}, {'changed': True} if failure == 'tools' else {'invented': True}]
            hashes = ['b' * 64, 'f' * 64 if failure == 'artifact' else 'b' * 64]
            with self.subTest(failure=failure), \
                 mock.patch.object(case_inputs.private_prepare, 'private_directory'), \
                 mock.patch.object(case_inputs.protected_inputs, 'read_private', side_effect=lambda path: self.files[path]), \
                 mock.patch.object(case_inputs.build_inputs, 'verify', return_value=self.inputs), \
                 mock.patch.object(case_inputs.protected_inputs, 'verify', return_value=state), \
                 mock.patch.object(case_inputs.private_prepare, 'expected_guard', return_value=guard), \
                 mock.patch.object(case_inputs.build_inputs.source_identity, 'verify_candidate', return_value=source), \
                 mock.patch.object(case_inputs.build_terminal_binding, 'verify', return_value=self.binding), \
                 mock.patch.object(case_inputs.private_build, 'sha', side_effect=hashes), \
                 mock.patch.object(case_inputs.private_build, 'check_tools', side_effect=tools), \
                 mock.patch.object(case_inputs.private_build, 'read_source', return_value=b'lock'), \
                 mock.patch.object(case_inputs.private_build, 'configuration', return_value={'config': 'invented'}), \
                 mock.patch.object(case_inputs.offline_registry, 'verify_staged', return_value={'registry': 'invented'}):
                with self.assertRaises(RuntimeError):
                    case_inputs.verify()


if __name__ == '__main__':
    unittest.main()
