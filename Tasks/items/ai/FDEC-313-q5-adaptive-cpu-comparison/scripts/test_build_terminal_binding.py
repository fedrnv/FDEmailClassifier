#!/usr/bin/env python3
"""Synthetic checks for the retained paired-build proof chain."""
import copy
import hashlib
import json
import unittest
import build_terminal_binding as binding
import test_build_records


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode('ascii')


class BuildTerminalTests(unittest.TestCase):
    def setUp(self):
        fixture = test_build_records.BuildRecordTests()
        fixture.setUp()
        self.build, self.expected = fixture.build, fixture.build['inputs']
        self.pid, self.nonce, self.invocation = 42, 'a' * 64, 'c' * 32
        self.gate = {'schema': 'fdec313-stage-gate/v1', 'unit': binding.UNIT, 'pid': self.pid,
                     'nonce': self.nonce, 'manifest': binding.MANIFEST, 'invocation': self.invocation}
        self.receipt = {'schema': 'fdec313-private-build-completion/v1', 'phase': 'complete',
                        'unit': binding.UNIT, 'pid': self.pid, 'nonce': self.nonce,
                        'manifest': binding.MANIFEST, 'invocation': self.invocation,
                        'build_sha256': hashlib.sha256(encoded(self.build)).hexdigest()}
        self.terminal = {'schema': 'fdec313-stage-terminal/v1', 'unit': binding.UNIT, 'phase': 'complete',
                         'manifest': binding.MANIFEST, 'nonce': self.nonce, 'invocation': self.invocation,
                         'artifact_sha256': hashlib.sha256(encoded(self.receipt)).hexdigest(),
                         'build_sha256': self.receipt['build_sha256'],
                         'gate_sha256': hashlib.sha256(encoded(self.gate)).hexdigest(), 'cgroup_state': 'empty',
                         'terminal_state': {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited',
                                            'Result': 'success', 'ExecMainCode': '1', 'ExecMainStatus': '0',
                                            'ControlGroup': '', 'InvocationID': self.invocation}}
        self.terminal_sha = hashlib.sha256(encoded(self.terminal)).hexdigest()

    def verify(self):
        return binding.verify(encoded(self.gate), encoded(self.receipt), encoded(self.build),
                              encoded(self.terminal), self.expected, self.terminal_sha)

    def test_exact_terminal_chain(self):
        self.assertEqual(len(self.verify()['artifacts']), 8)

    def test_tampering_and_failure_do_not_qualify(self):
        for field in ('manifest', 'nonce', 'invocation', 'artifact_sha256', 'build_sha256', 'gate_sha256'):
            old = copy.deepcopy(self.terminal)
            self.terminal[field] = 'f' * len(self.terminal[field])
            self.terminal_sha = hashlib.sha256(encoded(self.terminal)).hexdigest()
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.verify()
            self.terminal = old
        self.terminal['terminal_state']['ExecMainStatus'] = '1'
        self.terminal_sha = hashlib.sha256(encoded(self.terminal)).hexdigest()
        with self.assertRaises(ValueError):
            self.verify()
        self.terminal['terminal_state']['ExecMainStatus'] = '0'
        self.terminal_sha = hashlib.sha256(encoded(self.terminal)).hexdigest()
        self.expected = {'changed': True}
        with self.assertRaises(ValueError):
            self.verify()


if __name__ == '__main__':
    unittest.main()
