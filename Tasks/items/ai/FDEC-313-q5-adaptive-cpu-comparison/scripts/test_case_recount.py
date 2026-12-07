#!/usr/bin/env python3
"""Synthetic independent recount and tamper controls."""
import json
import unittest
import case_accounting
import case_io
import case_recount
import test_case_accounting


class RecountTests(unittest.TestCase):
    def test_retained_report_must_match_raw_case(self):
        corpus, rows, log = test_case_accounting.fixture()
        data = b''.join(json.dumps(row).encode() + b'\n' for row in rows)
        report, _ = case_io.account_prefix('small', data, log, corpus, json.loads, case_accounting.account)
        case = {'mode': 'small', 'metrics': {'outcome': 'success', 'returncode': 0},
                'report': report, 'resources': {}}
        result = case_recount.recount('small', case, data, log, corpus, json.loads)
        self.assertEqual(len(result['valid']), 24)
        case['report'] = dict(report, schema_valid=0)
        with self.assertRaises(ValueError):
            case_recount.recount('small', case, data, log, corpus, json.loads)
        with self.assertRaises(ValueError):
            case_recount.recount('small', dict(case, report=report), data[:-1], log, corpus, json.loads)

    def test_timeout_cannot_be_paired(self):
        corpus, rows, log = test_case_accounting.fixture()
        data = b''.join(json.dumps(row).encode() + b'\n' for row in rows)
        report, _ = case_io.account_prefix('small', data, log, corpus, json.loads, case_accounting.account)
        report.update(case_complete=False, pairing_eligible=False, full_path_pairing_eligible=False)
        case = {'mode': 'small', 'metrics': {'outcome': 'timeout', 'returncode': -9},
                'report': report, 'resources': {}}
        result = case_recount.recount('small', case, data, log, corpus, json.loads)
        self.assertFalse(result['report']['pairing_eligible'])


if __name__ == '__main__':
    unittest.main()
