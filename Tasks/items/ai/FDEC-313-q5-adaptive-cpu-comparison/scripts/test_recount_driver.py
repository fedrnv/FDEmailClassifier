#!/usr/bin/env python3
"""Synthetic controls for the recount driver's retained case inventory."""
import sys
import types
import unittest
import json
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

    def test_independent_comparison_is_type_exact_and_allows_only_extra_diagnostics(self):
        expected = {'cases': {'small': {'count': 24, 'valid': True}}, 'pairs': [1, 2]}
        self.assertTrue(recount_driver.included(expected, {'cases': {'small': {'count': 24, 'valid': True,
                                                                               'extra': 1}}, 'pairs': [1, 2]}))
        self.assertFalse(recount_driver.included(expected, {'cases': {'small': {'count': 23, 'valid': True}}, 'pairs': [1, 2]}))
        self.assertFalse(recount_driver.included({'valid': True}, {'valid': 1}))

    def test_primary_and_independent_recounts_match_on_synthetic_cases(self):
        import case_accounting
        import case_io
        import test_independent_recount
        corpus = [{'index': i, 'group': 'invented'} for i in range(25)]
        raw = {mode: test_independent_recount.fixture(mode) for mode in ('small', 'large', 'adaptive', 'long')}
        cases = {}
        for mode, value in raw.items():
            report, _ = case_io.account_prefix(mode, value['data'], value['log'], corpus, json.loads, case_accounting.account)
            case = {'mode': mode, 'metrics': value['metrics'], 'resources': value['resources'], 'report': report}
            cases[mode] = recount_driver.case_recount.recount(mode, case, value['data'], value['log'], corpus, json.loads)
        primary = recount_driver.case_aggregate.aggregate(cases)
        independent, independent_public = recount_driver.independent_recount.recount(raw, corpus, json.loads)
        self.assertTrue(recount_driver.included(primary, independent))
        self.assertTrue(recount_driver.included(recount_driver.case_aggregate.public_summary(primary), independent_public))


if __name__ == '__main__':
    unittest.main()
