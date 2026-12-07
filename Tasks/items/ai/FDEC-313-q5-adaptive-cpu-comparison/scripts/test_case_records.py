#!/usr/bin/env python3
"""Synthetic receipt, file-binding and failure-accounting controls."""
import copy
import hashlib
import json
import unittest
from unittest import mock
import case_records
import strict_parser


def fixture():
    value = 'a' * 64
    case = {'schema': 'fdec313-case/v1', 'phase': 'complete', 'mode': 'small', 'inputs': {},
            'metrics': {'outcome': 'success', 'returncode': 0, 'elapsed_seconds': 1.0,
                        'child_peak_rss_bytes': 1, 'child_user_seconds': 1.0, 'child_system_seconds': 0.0},
            'report': {'case_complete': True, 'pairing_eligible': True, 'full_path_pairing_eligible': True},
            'resources': {'memory_events': {'oom': 0, 'oom_kill': 0, 'max': 0}, 'cgroup_peak_bytes': 1},
            'log_sha256': value, 'output_sha256': value, 'corpus_sha256': value,
            'strict_parser_files': dict(strict_parser.FILES)}
    return case


def check(case, altered_file=False):
    data = json.dumps(case).encode()
    receipt = {'schema': 'fdec313-case-completion/v1', 'phase': 'accounted', 'unit': 'fdec313-case-small-v1',
               'pid': 12, 'nonce': 'b' * 64, 'manifest': 'c' * 64, 'invocation': 'd' * 32,
               'case_sha256': hashlib.sha256(data).hexdigest()}
    def sha(path):
        if path.name in strict_parser.FILES:
            return strict_parser.FILES[path.name]
        return 'b' * 64 if altered_file else 'a' * 64
    with mock.patch.object(case_records.os.path, 'lexists', return_value=True):
        return case_records.verify('small', json.dumps(receipt).encode(), data, 12, 'b' * 64, 'c' * 64, 'd' * 32, sha)


class CaseRecordsTests(unittest.TestCase):
    def test_receipt_and_private_files_are_bound(self):
        case = fixture()
        result = check(case)
        self.assertEqual(result['case_sha256'], hashlib.sha256(json.dumps(case).encode()).hexdigest())
        with self.assertRaises(ValueError):
            check(fixture(), altered_file=True)
        bad = fixture()
        bad['strict_parser_files']['_native.so'] = 'b' * 64
        with self.assertRaises(ValueError):
            check(bad)

    def test_failure_is_never_pairable(self):
        bad = fixture()
        bad['metrics']['outcome'] = 'timeout'
        bad['metrics']['returncode'] = -9
        with self.assertRaises(ValueError):
            check(bad)
        for key in ('case_complete', 'pairing_eligible', 'full_path_pairing_eligible'):
            bad['report'][key] = False
        check(bad)
        malformed = copy.deepcopy(bad)
        malformed['metrics']['returncode'] = 0
        malformed['metrics']['elapsed_seconds'] = 'invalid'
        with self.assertRaises(ValueError):
            check(malformed)


if __name__ == '__main__':
    unittest.main()
