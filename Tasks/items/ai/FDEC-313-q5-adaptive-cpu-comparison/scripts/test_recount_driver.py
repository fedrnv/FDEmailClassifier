#!/usr/bin/env python3
"""Synthetic controls for the recount driver's retained case inventory."""
import sys
import types
import unittest
from unittest import mock

try:
    import fcntl  # noqa: F401
except ImportError:
    sys.modules['fcntl'] = types.ModuleType('fcntl')
import recount_driver


class RecountDriverTests(unittest.TestCase):
    def test_all_prior_case_proofs_are_checked_in_order(self):
        with mock.patch.object(recount_driver.case_controller, 'verified_case') as verify, \
             mock.patch.object(recount_driver.os.path, 'lexists', return_value=False), \
             mock.patch.object(recount_driver.case_controller.base, 'cgroup_state', return_value='absent'):
            recount_driver.verify_cases()
        self.assertEqual(verify.call_args_list, [mock.call(mode, recount_driver.CASE_MANIFEST)
                                                for mode in ('deny', 'small', 'large', 'adaptive', 'long')])

    def test_unreconciled_case_fails_closed(self):
        with mock.patch.object(recount_driver.os.path, 'lexists', return_value=True):
            with self.assertRaises(RuntimeError):
                recount_driver.verify_cases()
        for state in ('populated', 'unknown'):
            with mock.patch.object(recount_driver.os.path, 'lexists', return_value=False), \
                 mock.patch.object(recount_driver.case_controller.base, 'cgroup_state', return_value=state):
                with self.assertRaises(RuntimeError):
                    recount_driver.verify_cases()

    def test_denial_inputs_and_report_must_match(self):
        case = {'inputs': {'revision': 1}, 'metrics': {'outcome': 'success', 'returncode': 0},
                'report': {'denied': True}}
        recount_driver.verify_case_inputs(case, {'revision': 1})
        with self.assertRaises(RuntimeError):
            recount_driver.verify_case_inputs(case, {'revision': 2})
        with mock.patch.object(recount_driver.case_runner, 'deny_report', return_value={'denied': True}):
            recount_driver.verify_denial(case, b'', '')
        with mock.patch.object(recount_driver.case_runner, 'deny_report', return_value={'denied': False}):
            with self.assertRaises(RuntimeError):
                recount_driver.verify_denial(case, b'', '')

    def test_duplicate_private_json_fields_are_rejected(self):
        with self.assertRaises(ValueError):
            recount_driver.load(b'{"schema":"a","schema":"b"}')


if __name__ == '__main__':
    unittest.main()
