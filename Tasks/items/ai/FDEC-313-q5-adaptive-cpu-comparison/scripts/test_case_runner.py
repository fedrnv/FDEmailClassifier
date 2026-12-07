#!/usr/bin/env python3
"""Synthetic controls for selected denial and failed-case accounting."""
import json
import unittest
from unittest import mock
import case_runner


def denial():
    rows = [
        {'kind': 'start', 'mode': 'deny', 'mask': 7, 'threads': 2, 'context': 2048,
         'stub': False, 'test_authority': True},
        {'kind': 'request', 'index': 0, 'outcome': 'error', 'native_decode_calls': 0},
        {'kind': 'complete', 'requests': 1, 'snapshot_released': True},
    ]
    data = b''.join(json.dumps(row).encode('ascii') + b'\n' for row in rows)
    cache = [f'FDEC313 cache role={role} flags=28 ubatch=512' for role in range(3)]
    marker = 'FDEC313 role=0 kind=general outcome=error status=backend attempts=0'
    return data, '\n'.join(cache + ['FDEC313 request index=0', marker])


class CaseRunnerTests(unittest.TestCase):
    def test_denial_requires_complete_single_error_and_no_decode(self):
        data, log = denial()
        self.assertTrue(case_runner.deny_report(data, log)['denied'])
        for bad_data, bad_log in ((data[:-1], log), (data, log + '\n' + log.splitlines()[-1]),
                                  (data, log + '\nFDEC313 decode role=0 kind=general status=0'),
                                  (data, log.replace('flags=28', 'flags=31', 1))):
            with self.assertRaises((ValueError, RuntimeError)):
                case_runner.deny_report(bad_data, bad_log)

    def test_bad_mode_does_not_create_failure_record(self):
        with mock.patch.object(case_runner, 'run_case', side_effect=ValueError('bad mode')):
            with mock.patch.object(case_runner, 'save') as save:
                with self.assertRaises(ValueError):
                    case_runner.main('bad', 'nonce', 'manifest', 'invocation')
                save.assert_not_called()


if __name__ == '__main__':
    unittest.main()
