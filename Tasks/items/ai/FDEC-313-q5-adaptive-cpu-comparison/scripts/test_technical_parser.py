#!/usr/bin/env python3
import copy
import unittest
import check_technical


class TechnicalParserTests(unittest.TestCase):
    def setUp(self):
        self.general = '\n'.join([
            'running 1 test',
            'test path::fdec313_adaptive_context_probe ...',
            'FDEC313 cache role=0 flags=28 ubatch=512',
            'FDEC313 cache role=1 flags=28 ubatch=512',
            'FDEC313 cache role=2 flags=28 ubatch=512',
            'FDEC313 guard role=0 general=1 tokens=7 capacity=2048',
            'FDEC313 decode role=0 kind=general status=0',
            'FDEC313 role=0 kind=general outcome=SafeFallback status=Abstained attempts=1',
            'FDEC313 guard role=1 general=1 tokens=7 capacity=2048',
            'FDEC313 decode role=1 kind=general status=0',
            'FDEC313 role=1 kind=general outcome=SafeFallback status=Abstained attempts=1',
            'test result: ok. 1 passed; 0 failed; 0 ignored;',
        ])
        self.security = '\n'.join([
            'running 1 test',
            'test path::fdec313_q5_security_preflight ...',
            'FDEC313 cache role=0 flags=28 ubatch=512',
            'FDEC313 cache role=1 flags=28 ubatch=512',
            'FDEC313 cache role=2 flags=28 ubatch=512',
            'FDEC313 guard role=2 general=0 tokens=7 capacity=512',
            'FDEC313 decode role=2 kind=security status=0 tokens=7 context=512',
            'test result: ok. 1 passed; 0 failed; 0 ignored;',
        ])
        self.records = [
            {'kind': 'start', 'mode': 'technical', 'stub': False, 'context': 2048, 'mask': 7},
            {'kind': 'request', 'index': 0, 'native_decode_calls': 2, 'outcome': 'error', 'error': 'wait:Runtime(ClassificationFailed)'},
            {'kind': 'complete', 'requests': 1, 'snapshot_released': True},
        ]

    def test_incomplete_or_unexpected_trace_fails(self):
        check_technical.check(self.general, self.security, self.records)
        for general, security in (
            (self.general.replace('1 passed', '0 passed'), self.security),
            (self.general.replace('kind=general status=0', 'kind=general status=1'), self.security),
            (self.general.replace('role=2 flags=28', 'role=2 flags=31'), self.security),
            (self.general, self.security.replace('role=2 flags=28', 'role=2 flags=31')),
            (self.general.replace('tokens=7 capacity=2048', 'tokens=0 capacity=2048'), self.security),
            (self.general, self.security.replace('tokens=7 context=512', 'tokens=0 context=512')),
            (self.general, self.security.replace('tokens=7 context=512', 'tokens=7 context=1')),
            (self.general + '\nFDEC313 role=0 kind=general outcome=error status=verification attempts=0', self.security),
            (self.general, self.security.replace('kind=security status=0', 'kind=security status=1')),
        ):
            with self.assertRaises(ValueError):
                check_technical.check(general, security, self.records)
        incomplete = copy.deepcopy(self.records)
        incomplete.pop()
        with self.assertRaises(ValueError):
            check_technical.check(self.general, self.security, incomplete)
        contradictory = copy.deepcopy(self.records)
        contradictory[1].update(outcome='schema_valid')
        with self.assertRaises(ValueError):
            check_technical.check(self.general, self.security, contradictory)


if __name__ == '__main__':
    unittest.main()
