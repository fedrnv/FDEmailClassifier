#!/usr/bin/env python3
"""Synthetic end-to-end checks for retained preparation proofs."""
import copy
import hashlib
import json
import unittest
import preparation_binding as binding


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode('ascii')


class BindingTests(unittest.TestCase):
    def setUp(self):
        self.manifest, self.nonce, self.invocation, self.pid = 'a' * 64, 'b' * 64, 'c' * 32, 42
        self.guard, self.corpus = b'invented guard', b'invented corpus'
        self.state = {'q5': {'checked': True}, 'adaptive': {'checked': True},
                      'corpus_sha256': hashlib.sha256(self.corpus).hexdigest()}
        self.gate = {'schema': 'fdec313-stage-gate/v1', 'unit': binding.UNIT, 'pid': self.pid,
                     'nonce': self.nonce, 'manifest': self.manifest, 'invocation': self.invocation}
        self.preparation = {'schema': 'fdec313-private-preparation/v1', 'phase': 'complete',
                            'inputs': self.state, 'guard_sha256': hashlib.sha256(self.guard).hexdigest(),
                            'corpus_sha256': hashlib.sha256(self.corpus).hexdigest()}
        self.receipt = {'schema': 'fdec313-private-stage-completion/v1', 'phase': 'complete',
                        'unit': binding.UNIT, 'pid': self.pid, 'nonce': self.nonce,
                        'manifest': self.manifest, 'invocation': self.invocation,
                        'preparation_sha256': hashlib.sha256(encoded(self.preparation)).hexdigest()}
        self.terminal = {'schema': 'fdec313-stage-terminal/v1', 'unit': binding.UNIT, 'phase': 'complete',
                         'manifest': self.manifest, 'nonce': self.nonce, 'invocation': self.invocation,
                         'artifact_sha256': hashlib.sha256(encoded(self.receipt)).hexdigest(),
                         'preparation_sha256': self.receipt['preparation_sha256'],
                         'gate_sha256': hashlib.sha256(encoded(self.gate)).hexdigest(),
                         'terminal_state': {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited',
                                            'Result': 'success', 'ExecMainCode': '1', 'ExecMainStatus': '0',
                                            'ControlGroup': '', 'InvocationID': self.invocation},
                         'cgroup_state': 'empty'}
        self.terminal_sha = hashlib.sha256(encoded(self.terminal)).hexdigest()

    def check(self):
        return binding.verify(encoded(self.gate), encoded(self.receipt), encoded(self.preparation),
                              self.guard, self.corpus, encoded(self.terminal), self.manifest, self.state,
                              self.guard, self.terminal_sha)

    def test_exact_complete_chain(self):
        self.assertEqual(self.check()['preparation_sha256'], self.receipt['preparation_sha256'])

    def test_tampering_or_incomplete_state_is_refused(self):
        for field in ('invocation', 'nonce', 'manifest', 'preparation_sha256', 'artifact_sha256', 'gate_sha256'):
            old = copy.deepcopy(self.terminal)
            self.terminal[field] = 'd' * len(self.terminal[field])
            self.terminal_sha = hashlib.sha256(encoded(self.terminal)).hexdigest()
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.check()
            self.terminal = old
        self.terminal['cgroup_state'] = 'populated'
        self.terminal_sha = hashlib.sha256(encoded(self.terminal)).hexdigest()
        with self.assertRaises(ValueError):
            self.check()
        self.terminal['cgroup_state'] = 'empty'
        self.terminal['terminal_state']['ExecMainStatus'] = '1'
        self.terminal_sha = hashlib.sha256(encoded(self.terminal)).hexdigest()
        with self.assertRaises(ValueError):
            self.check()
        self.terminal['terminal_state']['ExecMainStatus'] = '0'
        self.terminal_sha = hashlib.sha256(encoded(self.terminal)).hexdigest()
        self.corpus = b'changed corpus'
        with self.assertRaises(ValueError):
            self.check()

    def test_gate_receipt_and_source_tampering_are_refused(self):
        self.gate['pid'] += 1
        with self.assertRaises(ValueError):
            self.check()
        self.gate['pid'] -= 1
        self.receipt['invocation'] = 'd' * 32
        with self.assertRaises(ValueError):
            self.check()
        self.receipt['invocation'] = self.invocation
        self.guard = b'changed guard'
        with self.assertRaises(ValueError):
            self.check()

    def test_terminal_pin_and_duplicate_gate_fields_are_refused(self):
        self.terminal_sha = 'f' * 64
        with self.assertRaises(ValueError):
            self.check()
        self.terminal_sha = hashlib.sha256(encoded(self.terminal)).hexdigest()
        duplicate_gate = encoded(self.gate).replace(b'"pid":42', b'"pid":42,"pid":42')
        with self.assertRaises(ValueError):
            binding.verify(duplicate_gate, encoded(self.receipt), encoded(self.preparation), self.guard, self.corpus,
                           encoded(self.terminal), self.manifest, self.state, self.guard, self.terminal_sha)


if __name__ == '__main__':
    unittest.main()
