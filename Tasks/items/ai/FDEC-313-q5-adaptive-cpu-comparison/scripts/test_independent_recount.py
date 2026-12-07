#!/usr/bin/env python3
"""Synthetic controls for independent arithmetic and private/public separation."""
import copy
import json
import unittest

import independent_recount as subject
from test_trace_parser import caches, completed_roles


def fixture(mode):
    indices = list(range(24)) if mode in ('small', 'large') else [24]
    ctx = 1280 if mode in ('small', 'adaptive') else 2048
    rows = [{'kind': 'start', 'mode': mode, 'mask': 7, 'threads': 2, 'context': ctx,
             'stub': False, 'test_authority': True, 'preparation_seconds': 0.1,
             'startup_seconds': 0.2, 'snapshot_bytes': 100}]
    lines = caches()
    for i in indices:
        value = {'label': 'private-result', 'security': {'spam': 'unknown', 'phishing': 'clear', 'malware': 'unknown'}}
        rows.append({'kind': 'request', 'index': i, 'group': 'invented', 'seconds': float(i + 1),
                     'native_decode_calls': 2, 'rss_kib': 10, 'hwm_kib': 20,
                     'outcome': 'schema_valid', 'result': value})
        lines += [f'FDEC313 request index={i}', f'FDEC313 phase=first_begin context={ctx}']
        if mode == 'adaptive':
            lines += ['FDEC313 guard role=0 general=1 tokens=-1400 capacity=1280',
                      'FDEC313 role=0 kind=general outcome=error status=context attempts=0',
                      'FDEC313 phase=first_end context=1280 context_error=true',
                      'FDEC313 phase=large_open_begin owners=0'] + caches()
            lines += ['FDEC313 phase=large_open_done owners=1 millis=3',
                      'FDEC313 phase=retry_begin context=2048'] + completed_roles(2048)
            lines += ['FDEC313 phase=retry_end context_error=false', 'FDEC313 phase=restore_begin owners=0']
            lines += caches() + ['FDEC313 phase=restore_done owners=1 context=1280 millis=4']
        else:
            lines += completed_roles(ctx) + [f'FDEC313 phase=first_end context={ctx} context_error=false']
    rows.append({'kind': 'complete', 'requests': len(indices), 'snapshot_released': True})
    return {'data': encode(rows), 'log': '\n'.join(lines),
            'metrics': {'outcome': 'success', 'returncode': 0, 'elapsed_seconds': 4.0, 'child_peak_rss_bytes': 5},
            'resources': {'cgroup_peak_bytes': 6, 'memory_events': {'oom': 0}}}


def encode(rows):
    return b''.join(json.dumps(row).encode() + b'\n' for row in rows)


def row_edit(case, change):
    rows = [json.loads(line) for line in case['data'].splitlines()]
    change(rows)
    case['data'] = encode(rows)


class RecountTests(unittest.TestCase):
    def setUp(self):
        self.corpus = [{'index': i, 'group': 'invented'} for i in range(25)]
        self.cases = {mode: fixture(mode) for mode in subject.MODES}

    def count(self):
        return subject.recount(self.cases, self.corpus, json.loads)

    def test_complete_security_transitions_and_long_privacy(self):
        row_edit(self.cases['large'], lambda rows: rows[2]['result']['security'].__setitem__('spam', 'flagged'))
        private, public = self.count()
        pair = private['short_pair']
        self.assertEqual((pair['validated_pairs'], pair['pairs_with_identical_result']), (24, 23))
        self.assertEqual(pair['security_fields']['spam']['transitions']['unknown_to_flagged'], 1)
        self.assertEqual(pair['security_fields']['spam']['transitions']['unknown_to_unknown'], 23)
        self.assertTrue(pair['full_path_pairing_eligible'])
        self.assertTrue(private['long_pair']['full_path_pairing_eligible'])
        self.assertNotIn('long_pair', public)
        self.assertNotIn('private-result', json.dumps((private, public)))
        self.assertNotIn('case_complete', public['long_resources']['adaptive'])
        self.assertEqual(public['long_resources']['adaptive']['large_open_millis'], 3)
        self.assertEqual(public['long_resources']['adaptive']['restore_millis'], 4)

    def test_partial_duplicate_parser_and_child_failure_never_full(self):
        self.cases['large']['data'] += b'{"truncated":'
        private, _ = self.count()
        self.assertEqual(private['short_pair']['validated_pairs'], 24)
        self.assertFalse(private['short_pair']['complete_pairing_eligible'])
        self.cases['large'] = fixture('large')
        row_edit(self.cases['large'], lambda rows: rows[2].__setitem__('index', 0))
        private, _ = self.count()
        self.assertEqual(private['cases']['large']['duplicate_indices'], 1)
        self.assertEqual(private['short_pair']['validated_pairs'], 0)
        self.cases['large'] = fixture('large')
        self.cases['large']['metrics']['outcome'] = 'failure'
        self.cases['large']['metrics']['returncode'] = 1
        private, _ = self.count()
        self.assertFalse(private['short_pair']['complete_pairing_eligible'])
        private, _ = subject.recount(self.cases, self.corpus, lambda _: None)
        self.assertEqual(private['cases']['small']['invalid'], 24)

    def test_fallback_not_full_and_trace_error_not_counted(self):
        self.cases['large']['log'] = self.cases['large']['log'].replace(
            'outcome=UncalibratedModel status=Classified attempts=1',
            'outcome=SafeFallback status=Abstained attempts=1', 1)
        private, _ = self.count()
        self.assertEqual(private['cases']['large']['fallback'], 1)
        self.assertTrue(private['short_pair']['complete_pairing_eligible'])
        self.assertFalse(private['short_pair']['full_path_pairing_eligible'])
        self.cases['large']['log'] = self.cases['large']['log'].replace('flags=28', 'flags=31', 1)
        private, _ = self.count()
        self.assertFalse(private['cases']['large']['cache_confirmed'])
        self.assertEqual(private['cases']['large']['trace_unconfirmed'], 24)

    def test_resources_and_nonfinite_rejected(self):
        private, _ = self.count()
        self.assertEqual(private['cases']['small']['observed_request_median_seconds'], 12.5)
        self.assertEqual(private['cases']['small']['observed_request_peak_hwm_kib'], 20)
        self.cases['small']['metrics']['elapsed_seconds'] = float('nan')
        with self.assertRaises(ValueError):
            self.count()

    def test_errors_and_malformed_records_are_not_full(self):
        def error(rows):
            rows[1].pop('result')
            rows[1]['outcome'] = 'error'
            rows[1]['error'] = 'synthetic'
        row_edit(self.cases['large'], error)
        private, _ = self.count()
        self.assertEqual(private['cases']['large']['errors'], 1)
        self.assertEqual(private['short_pair']['validated_pairs'], 23)
        self.assertFalse(private['short_pair']['full_path_pairing_eligible'])
        self.cases['large'] = fixture('large')
        self.cases['large']['data'] += b'{"bad": 1, "bad": 2}\n'
        private, _ = self.count()
        self.assertTrue(private['cases']['large']['record_file_invalid'])
        self.assertFalse(private['short_pair']['complete_pairing_eligible'])


if __name__ == '__main__':
    unittest.main()
