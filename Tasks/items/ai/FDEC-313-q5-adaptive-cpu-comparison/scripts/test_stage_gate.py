#!/usr/bin/env python3
"""Synthetic negative tests for identity, malformed gates and deadlines."""
import json
import unittest
import stage_gate


class GateTests(unittest.TestCase):
    def setUp(self):
        self.unit, self.pid, self.nonce, self.manifest = 'fdec313-private-prepare-v1', 42, 'a' * 64, 'b' * 64
        self.record = {'schema': 'fdec313-stage-gate/v1', 'unit': self.unit, 'pid': self.pid,
                       'nonce': self.nonce, 'manifest': self.manifest, 'invocation': 'c' * 32}

    def test_exact_identity(self):
        raw = json.dumps(self.record).encode()
        self.assertEqual(stage_gate.validate(raw, self.unit, self.pid, self.nonce, self.manifest), 'c' * 32)
        for key in self.record:
            bad = dict(self.record, **{key: 'wrong'})
            with self.subTest(key=key), self.assertRaises((ValueError, TypeError)):
                stage_gate.validate(json.dumps(bad).encode(), self.unit, self.pid, self.nonce, self.manifest)
        with self.assertRaises(ValueError):
            stage_gate.validate(b'{"pid":42,"pid":42}', self.unit, self.pid, self.nonce, self.manifest)

    def test_timeout_and_unreadable_do_not_release(self):
        now = [0.0]
        def clock():
            return now[0]
        def sleep(seconds):
            now[0] += seconds
        def absent():
            raise FileNotFoundError()
        with self.assertRaises(TimeoutError):
            stage_gate.wait(absent, self.unit, self.pid, self.nonce, self.manifest, 0.3, clock, sleep)
        def denied():
            raise PermissionError()
        with self.assertRaises(PermissionError):
            stage_gate.wait(denied, self.unit, self.pid, self.nonce, self.manifest, 0.3, clock, sleep)
        with self.assertRaises(ValueError):
            stage_gate.wait(absent, self.unit, self.pid, self.nonce, self.manifest, float('nan'), clock, sleep)


if __name__ == '__main__':
    unittest.main()
