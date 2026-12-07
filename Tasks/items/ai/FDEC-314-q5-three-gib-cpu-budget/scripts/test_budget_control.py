#!/usr/bin/env python3
"""Synthetic controls for capped-unit identity, pressure and failure accounting."""
import json
import unittest
import budget_control as control


class BudgetControlTests(unittest.TestCase):
    def setUp(self):
        self.unit, self.pid, self.nonce, self.manifest = control.UNITS[1], 123, 'a' * 64, 'b' * 64
        self.gate = {'schema': 'fdec314-gate/v1', 'unit': self.unit, 'pid': self.pid,
                     'nonce': self.nonce, 'manifest': self.manifest, 'invocation': 'c' * 32}
        self.psi = 'some avg10=0.00 avg60=0.00 avg300=0.00 total=4\nfull avg10=1.00 avg60=0.01 avg300=0.00 total=2\n'

    def test_gate_requires_exact_identity(self):
        data = json.dumps(self.gate).encode()
        self.assertEqual(control.validate_gate(data, self.unit, self.pid, self.nonce, self.manifest), 'c' * 32)
        for bad in (dict(self.gate, pid=124), dict(self.gate, invocation='bad'), dict(self.gate, extra=1)):
            with self.assertRaises(ValueError):
                control.validate_gate(json.dumps(bad).encode(), self.unit, self.pid, self.nonce, self.manifest)
        with self.assertRaises(ValueError):
            control.validate_gate(b'{"schema":"a","schema":"b"}', self.unit, self.pid, self.nonce, self.manifest)

    def test_limits_are_exact_and_bounded(self):
        self.assertTrue(control.limits_ok(str(control.LIMIT), '0', '200000 100000', '128'))
        for args in ((str(control.LIMIT + 1), '0', '200000 100000', '128'),
                     (str(control.LIMIT), '1', '200000 100000', '128'),
                     (str(control.LIMIT), '0', '200001 100000', '128'),
                     (str(control.LIMIT), '0', 'max 100000', '128'),
                     (str(control.LIMIT), '0', '200000 100000', '129')):
            self.assertFalse(control.limits_ok(*args))

    def test_live_properties_and_runtime_are_exact(self):
        live = dict(control.LIVE_PROPERTIES, RuntimeMaxUSec='3h', MainPID='123',
                    ControlGroup='/system.slice/' + self.unit + '.service', InvocationID='c' * 32)
        self.assertEqual(control.validate_live(live, self.unit, '3h'), 123)
        for key in live:
            bad = dict(live)
            bad[key] = 'invalid'
            with self.subTest(key=key), self.assertRaises(ValueError):
                control.validate_live(bad, self.unit, '3h')
        with self.assertRaises(ValueError):
            control.validate_live(live, self.unit, '30min')

    def test_max_pressure_is_not_oom(self):
        events = 'low 0\nhigh 0\nmax 9\noom 0\noom_kill 0\n'
        snap = control.sample('100', '200', events, 'anon 20\nfile 50\nshmem 10\n', self.psi)
        self.assertEqual(control.validate_sample(snap), snap)
        self.assertEqual(snap['events']['max'], 9)
        self.assertEqual(control.classify('success', {'outcome': 'success', 'returncode': 0},
                                          {'case_complete': True}, snap['events']), 'records_complete')
        self.assertEqual(control.classify('success', {'outcome': 'success', 'returncode': 0},
                                          {'case_complete': True}, dict(snap['events'], oom=1)), 'oom_observed')
        self.assertEqual(control.classify('oom-kill', None, None, snap['events']), 'oom_kill')
        self.assertEqual(control.classify('unknown', None, None, snap['events']), 'unknown')
        self.assertEqual(control.classify('unknown', None, None, None), 'unknown')
        self.assertEqual(control.classify('oom-kill', None, None, None), 'oom_kill')
        self.assertEqual(control.classify('success', {'outcome': 'timeout', 'returncode': -9},
                                          None, snap['events']), 'timeout')
        self.assertEqual(control.classify('success', {'outcome': 'success', 'returncode': 0},
                                          {'case_complete': False}, snap['events']), 'incomplete')
        self.assertEqual(control.classify('success', {'outcome': 'success', 'returncode': False},
                                          {'case_complete': True}, snap['events']), 'incomplete')

    def test_complete_records_do_not_imply_all_roles_completed(self):
        report = {'expected': 24, 'observed': 24, 'schema_valid': 24, 'all_roles_completed': 24,
                  'errors': 0, 'missing': 0, 'invalid': 0, 'trace_unconfirmed': 0, 'fallback': 0,
                  'case_complete': True, 'cache_confirmed': True, 'full_path_pairing_eligible': True,
                  'record_file_invalid': False, 'record_file_trailing_partial': False}
        self.assertTrue(control.full_path_ok(report, 24))
        self.assertFalse(control.full_path_ok(dict(report, fallback=1), 24))
        self.assertFalse(control.full_path_ok(dict(report, all_roles_completed=23), 24))
        self.assertFalse(control.full_path_ok(dict(report, observed=True), 24))
        self.assertFalse(control.full_path_ok(dict(report, record_file_trailing_partial=True), 24))

    def test_malformed_counters_and_pressure_fail_closed(self):
        for data in ('max 1\nmax 2\noom 0\noom_kill 0\n', 'max 1\noom 0\n', 'max -1\noom 0\noom_kill 0\n'):
            with self.assertRaises(ValueError):
                control.counters(data, control.EVENT_KEYS, control.REQUIRED_EVENTS)
        for data in (self.psi.replace('avg10=0.00', 'avg10=nan', 1), self.psi.splitlines()[0],
                     self.psi.replace('total=4', 'total=-1', 1)):
            with self.assertRaises(ValueError):
                control.pressure(data)
        sample = control.sample('100', '200', 'max 0\noom 0\noom_kill 0\n',
                                'anon 20\nfile 50\nshmem 10\n', self.psi)
        sample['events']['oom'] = False
        with self.assertRaises(ValueError):
            control.validate_sample(sample)


if __name__ == '__main__':
    unittest.main()
