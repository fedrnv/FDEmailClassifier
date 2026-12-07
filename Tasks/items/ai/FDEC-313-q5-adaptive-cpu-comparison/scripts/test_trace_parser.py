#!/usr/bin/env python3
"""Synthetic negative tests for role, context and cache trace accounting."""
import unittest
import trace_parser


def caches():
    return [f'FDEC313 cache role={role} flags=28 ubatch=512' for role in range(3)]


def completed_roles(context):
    lines = []
    for role in (0, 1):
        lines += [
            f'FDEC313 guard role={role} general=1 tokens=12 capacity={context}',
            f'FDEC313 guard role={role} general=1 tokens=14 capacity={context}',
            f'FDEC313 generation role={role} tokens=100 context={context} reserve=512',
            f'FDEC313 decode role={role} kind=general status=0',
            f'FDEC313 role={role} kind=general outcome=UncalibratedModel status=Classified attempts=1',
        ]
    lines += [
        f'FDEC313 guard role=2 general=0 tokens=14 capacity={context}',
        f'FDEC313 decode role=2 kind=security status=0 tokens=14 context={context}',
        'FDEC313 role=2 kind=security outcome=ok',
    ]
    return lines


class TraceTests(unittest.TestCase):
    def test_short_complete_and_missing_security(self):
        lines = caches() + ['FDEC313 request index=0', 'FDEC313 phase=first_begin context=1280']
        lines += completed_roles(1280) + ['FDEC313 phase=first_end context=1280 context_error=false']
        log = '\n'.join(lines)
        self.assertEqual(trace_parser.check_cache(log, 1), 3)
        row = {'outcome': 'schema_valid', 'native_decode_calls': 2}
        trace = trace_parser.records(log, [0])[0]
        self.assertEqual(trace_parser.check_result_trace('small', row, trace), ['first_begin', 'first_end'])
        self.assertTrue(trace_parser.all_roles_completed('small', row, trace))
        error = {'outcome': 'error', 'native_decode_calls': 2}
        self.assertFalse(trace_parser.all_roles_completed('small', error, trace))
        missing = log.replace('FDEC313 role=2 kind=security outcome=ok\n', '')
        with self.assertRaises(RuntimeError):
            trace_parser.check_result_trace('small', row, trace_parser.records(missing, [0])[0])
        with self.assertRaises(RuntimeError):
            trace_parser.check_cache(log.replace('flags=28', 'flags=31', 1), 1)
        with self.assertRaises(RuntimeError):
            broken = log.replace('first_end context=1280 context_error=false', 'first_end context=1280 context_error=true')
            trace_parser.check_result_trace('small', row, trace_parser.records(broken, [0])[0])
        with self.assertRaises(RuntimeError):
            broken = log.replace('kind=security status=0 tokens=14 context=1280', 'kind=security status=0 tokens=14 context=1')
            trace_parser.check_result_trace('small', row, trace_parser.records(broken, [0])[0])
        with self.assertRaises(RuntimeError):
            broken = log.replace('FDEC313 generation role=0 tokens=100 context=1280 reserve=512\n', '')
            trace_parser.check_result_trace('small', row, trace_parser.records(broken, [0])[0])

    def test_long_retry_requires_restore_and_all_roles(self):
        lines = caches() + [
            'FDEC313 request index=24', 'FDEC313 phase=first_begin context=1280',
            'FDEC313 guard role=0 general=1 tokens=-1400 capacity=1280',
            'FDEC313 role=0 kind=general outcome=error status=context attempts=0',
            'FDEC313 phase=first_end context=1280 context_error=true',
            'FDEC313 phase=large_open_begin owners=0',
        ]
        lines += caches() + ['FDEC313 phase=large_open_done owners=1 millis=3',
                             'FDEC313 phase=retry_begin context=2048']
        lines += completed_roles(2048) + ['FDEC313 phase=retry_end context_error=false',
                                          'FDEC313 phase=restore_begin owners=0']
        lines += caches() + ['FDEC313 phase=restore_done owners=1 context=1280 millis=4']
        log = '\n'.join(lines)
        self.assertEqual(trace_parser.check_cache(log, 3), 9)
        row = {'outcome': 'schema_valid', 'native_decode_calls': 2}
        trace = trace_parser.records(log, [24])[24]
        self.assertEqual(len(trace_parser.check_result_trace('adaptive', row, trace)), 8)
        missing = log.replace('FDEC313 phase=restore_done owners=1 context=1280 millis=4', '')
        with self.assertRaises(RuntimeError):
            trace_parser.check_result_trace('adaptive', row, trace_parser.records(missing, [24])[24])
        with self.assertRaises(RuntimeError):
            broken = log.replace('tokens=-1400 capacity=1280', 'tokens=100 capacity=1280')
            trace_parser.check_result_trace('adaptive', row, trace_parser.records(broken, [24])[24])
        with self.assertRaises(RuntimeError):
            broken = log.replace('FDEC313 guard role=0 general=1 tokens=-1400 capacity=1280\nFDEC313 role=0 kind=general outcome=error status=context attempts=0',
                                 'FDEC313 role=0 kind=general outcome=error status=context attempts=0\nFDEC313 guard role=0 general=1 tokens=-1400 capacity=1280')
            trace_parser.check_result_trace('adaptive', row, trace_parser.records(broken, [24])[24])
        with self.assertRaises(RuntimeError):
            broken = log.replace('FDEC313 role=0 kind=general outcome=error status=context attempts=0',
                                 'FDEC313 decode role=0 kind=general status=0\nFDEC313 role=0 kind=general outcome=error status=context attempts=0')
            trace_parser.check_result_trace('adaptive', {'outcome': 'schema_valid', 'native_decode_calls': 3}, trace_parser.records(broken, [24])[24])
        with self.assertRaises(RuntimeError):
            broken = log.replace('retry_end context_error=false', 'retry_end context_error=true')
            trace_parser.check_result_trace('adaptive', row, trace_parser.records(broken, [24])[24])
        with self.assertRaises(RuntimeError):
            broken = '\n'.join(caches() * 3 + lines[3:])
            trace_parser.check_cache(broken, 3)


if __name__ == '__main__':
    unittest.main()
