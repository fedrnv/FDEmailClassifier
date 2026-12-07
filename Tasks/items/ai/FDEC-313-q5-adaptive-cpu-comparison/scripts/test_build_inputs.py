#!/usr/bin/env python3
"""Synthetic checks for build input-chain orchestration."""
import hashlib
import json
import unittest
from pathlib import Path
from unittest import mock
import build_inputs


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode('ascii')


class BuildInputsTests(unittest.TestCase):
    def test_control_summary_requires_expected_bytes_and_shape(self):
        value = {'phase': 'complete', 'tests': 1}
        data = encoded(value)
        with mock.patch.object(build_inputs.protected_inputs, 'read_private', return_value=data):
            build_inputs.control_summary('invented', hashlib.sha256(data).hexdigest(), value)
            with self.assertRaises(RuntimeError):
                build_inputs.control_summary('invented', 'f' * 64, value)
            with self.assertRaises(RuntimeError):
                build_inputs.control_summary('invented', hashlib.sha256(data).hexdigest(), {'phase': 'partial'})

    def test_checks_sources_preparation_and_pin_before_return(self):
        pin = encoded({'schema': 'fdec313-private-preparation-pin/v1',
                       'manifest': build_inputs.PREP_MANIFEST, 'terminal_sha256': 'a' * 64,
                       'technical_output_sha256': 'b' * 64})
        files = {build_inputs.PIN: pin, build_inputs.ROOT / (build_inputs.UNIT + '-gate.json'): b'gate',
                 build_inputs.private_prepare.DESTINATION / 'stage-completion.json': b'receipt',
                 build_inputs.private_prepare.DESTINATION / 'preparation.json': b'preparation',
                 build_inputs.private_prepare.DESTINATION / 'guard-list.txt': b'guard',
                 build_inputs.private_prepare.DESTINATION / 'corpus.json': b'corpus',
                 build_inputs.ROOT / (build_inputs.UNIT + '-terminal.json'): b'terminal',
                 build_inputs.ROOT / 'technical-output.sha256': b'technical manifest',
                 Path(build_inputs.__file__).resolve().parent / 'check_technical.py': b'def check(*args): pass\n',
                 **{path: b'positive' for path in build_inputs.positive_control.FILES}}
        with mock.patch.object(build_inputs.private_prepare, 'private_directory'), \
             mock.patch.object(build_inputs, 'control_summary') as controls, \
             mock.patch.object(build_inputs, 'CHECK_TECHNICAL_SHA', hashlib.sha256(b'def check(*args): pass\n').hexdigest()), \
             mock.patch.object(build_inputs.positive_control, 'verify') as positive, \
             mock.patch.object(build_inputs.protected_inputs, 'read_private', side_effect=lambda path: files[path]), \
             mock.patch.object(build_inputs.protected_inputs, 'verify', return_value={'invented': True}), \
             mock.patch.object(build_inputs.private_prepare, 'expected_guard', return_value=b'guard'), \
             mock.patch.object(build_inputs.preparation_binding, 'verify', return_value={'verified': True}) as binding, \
             mock.patch.object(build_inputs.source_identity, 'verify_candidate', return_value={'file_count': 1}) as source:
            result = build_inputs.verify()
        self.assertEqual(controls.call_count, 4)
        binding.assert_called_once()
        source.assert_called_once()
        positive.assert_called_once()
        self.assertEqual(result['guard_sha256'], hashlib.sha256(b'guard').hexdigest())
        self.assertEqual(binding.call_args.args[-1], 'a' * 64)

    def test_invalid_pin_stops_before_protected_verification(self):
        with mock.patch.object(build_inputs.private_prepare, 'private_directory'), \
             mock.patch.object(build_inputs.protected_inputs, 'read_private', return_value=b'{}'), \
             mock.patch.object(build_inputs.protected_inputs, 'verify') as verify:
            with self.assertRaises(RuntimeError):
                build_inputs.verify()
        verify.assert_not_called()


if __name__ == '__main__':
    unittest.main()
