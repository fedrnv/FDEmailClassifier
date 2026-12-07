#!/usr/bin/env python3
"""Synthetic tests ensure partial and fallback cases cannot look fully valid."""
import copy
import json
import unittest
import case_accounting
from test_trace_parser import caches, completed_roles


def fixture():
    corpus = [{'index': i, 'group': 'invented'} for i in range(25)]
    rows = [{'kind': 'start', 'mode': 'small', 'mask': 7, 'threads': 2,
             'context': 1280, 'stub': False, 'test_authority': True}]
    log = caches()
    for i in range(24):
        rows.append({'kind': 'request', 'index': i, 'group': 'invented', 'seconds': 1.0,
                     'native_decode_calls': 2, 'rss_kib': 10, 'hwm_kib': 20,
                     'outcome': 'schema_valid', 'result': {'sample': 'synthetic'}})
        log.extend([f'FDEC313 request index={i}', 'FDEC313 phase=first_begin context=1280'])
        log.extend(completed_roles(1280))
        log.append('FDEC313 phase=first_end context=1280 context_error=false')
    rows.append({'kind': 'complete', 'requests': 24, 'snapshot_released': True})
    return corpus, rows, '\n'.join(log)


class AccountingTests(unittest.TestCase):
    def test_complete_result_and_fallback_are_distinguished(self):
        corpus, rows, log = fixture()
        report, private = case_accounting.account('small', rows, log, corpus, json.loads)
        self.assertTrue(report['case_complete'])
        self.assertTrue(report['pairing_eligible'])
        self.assertTrue(report['full_path_pairing_eligible'])
        self.assertEqual((report['schema_valid'], report['all_roles_completed'], report['fallback']), (24, 24, 0))
        self.assertEqual(len(private), 24)
        log = log.replace('outcome=UncalibratedModel status=Classified attempts=1',
                          'outcome=SafeFallback status=Abstained attempts=1', 1)
        report, _ = case_accounting.account('small', rows, log, corpus, json.loads)
        self.assertEqual((report['schema_valid'], report['all_roles_completed'], report['fallback']), (24, 23, 1))
        self.assertTrue(report['pairing_eligible'])
        self.assertFalse(report['full_path_pairing_eligible'])

    def test_incomplete_bad_parser_and_missing_cache_never_confirm(self):
        corpus, rows, log = fixture()
        partial = copy.deepcopy(rows)
        partial.pop(4)
        report, private = case_accounting.account('small', partial, log, corpus, json.loads)
        self.assertEqual((report['missing'], report['schema_valid'], len(private)), (1, 0, 0))
        unfinished = copy.deepcopy(rows[:-2])
        report, private = case_accounting.account('small', unfinished, log, corpus, json.loads)
        self.assertEqual((report['missing'], report['schema_valid'], len(private)), (1, 23, 23))
        self.assertFalse(report['pairing_eligible'])
        report, private = case_accounting.account('small', rows, log, corpus, lambda _: None)
        self.assertEqual((report['invalid'], report['schema_valid'], len(private)), (24, 0, 0))
        report, private = case_accounting.account('small', rows, log.replace('role=2 flags=28', 'role=2 flags=31', 1), corpus, json.loads)
        self.assertFalse(report['cache_confirmed'])
        self.assertEqual((report['trace_unconfirmed'], len(private)), (24, 0))
        missing_start = copy.deepcopy(rows[1:])
        missing_start[0] = dict(missing_start[0], outcome='error', error='synthetic failure')
        report, private = case_accounting.account('small', missing_start, log, corpus, json.loads)
        self.assertEqual((report['observed'], report['missing'], report['raw_errors'], len(private)), (24, 0, 1, 0))
        self.assertTrue(report['invalid_start'])
        duplicate = copy.deepcopy(rows)
        duplicate[2]['index'] = 0
        report, private = case_accounting.account('small', duplicate, log, corpus, json.loads)
        self.assertEqual((report['observed'], report['missing'], report['duplicate_indices'], len(private)), (23, 1, 1, 0))


if __name__ == '__main__':
    unittest.main()
