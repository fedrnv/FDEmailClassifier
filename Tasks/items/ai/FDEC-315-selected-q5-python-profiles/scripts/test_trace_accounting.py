import unittest
import trace_accounting


def trace(*lines):
    return ('\n'.join('FDEC315 ' + line for line in lines) + '\n').encode()


class TraceAccountingTests(unittest.TestCase):
    def test_complete_general_and_security_with_omitted_role(self):
        value = trace('input=0 event=begin', 'phase=first', 'role=0 general=begin',
                      'native=guard-enter', 'native=tokenize-enter', 'native=generate-enter',
                      'role=0 general=ok origin=UncalibratedModel attempts=1', 'compose=fallback-833',
                      'role=2 security=begin', 'native=guard-enter', 'native=security-enter',
                      'role=2 security=ok', 'phase=end', 'input=0 event=end')
        self.assertEqual(trace_accounting.account(value, 5, 1, {0: 'valid'})['full_paths'], 1)

    def test_fallback_is_not_counted_as_full_path(self):
        value = trace('input=0 event=begin', 'phase=first', 'role=0 general=begin',
                      'native=guard-enter', 'native=tokenize-enter', 'native=generate-enter',
                      'role=0 general=ok origin=SafeFallback attempts=1', 'phase=end', 'input=0 event=end')
        result = trace_accounting.account(value, 1, 1, {0: 'valid'})
        self.assertEqual((result['full_paths'], result['fallbacks']), (0, 1))
        incomplete = value.replace(b'FDEC315 native=generate-enter\n', b'')
        result = trace_accounting.account(incomplete, 1, 1, {0: 'valid'})
        self.assertEqual((result['full_paths'], result['fallbacks']), (0, 1))

    def test_singleton_denial_precedes_all_native_entries(self):
        value = trace('input=0 event=begin', 'phase=first', 'role=0 general=begin',
                      'guard=denied purpose=general', 'role=0 general=error category=backend',
                      'phase=end', 'input=0 event=end')
        self.assertEqual(trace_accounting.account(value, 1, 1, {0: 'rejected_unattributed'}, denial=True)['guard_denials'], 1)
        with self.assertRaises(ValueError):
            trace_accounting.account(value.replace(b'guard=denied', b'native=guard-enter\nFDEC315 guard=denied'),
                                     1, 1, {0: 'rejected_unattributed'}, denial=True)
        with self.assertRaises(ValueError):
            trace_accounting.account(value.replace(b'general=error category=backend', b'general=ok origin=UncalibratedModel attempts=1'),
                                     1, 1, {0: 'rejected_unattributed'}, denial=True)
        with self.assertRaises(ValueError):
            trace_accounting.account(value, 1, 1, {0: 'valid'}, denial=True)
        security = trace('input=0 event=begin', 'phase=first', 'role=2 security=begin',
                         'guard=denied purpose=security', 'role=2 security=classifier',
                         'phase=end', 'input=0 event=end')
        self.assertEqual(trace_accounting.account(security, 4, 1, {0: 'rejected_unattributed'},
                                                  denial=True)['guard_denials'], 1)

    def test_retry_requires_context_and_incomplete_logs_are_rejected(self):
        value = trace('input=0 event=begin', 'phase=first', 'role=0 general=begin',
                      'role=0 general=error category=context', 'phase=retry', 'role=0 general=begin',
                      'native=guard-enter', 'native=tokenize-enter', 'native=generate-enter',
                      'role=0 general=ok origin=UncalibratedModel attempts=1', 'phase=restore',
                      'phase=end', 'input=0 event=end')
        result = trace_accounting.account(value, 1, 1, {0: 'valid'})
        self.assertEqual((result['full_paths'], result['retries']), (1, 1))
        with self.assertRaises(ValueError):
            trace_accounting.account(value.replace(b'category=context', b'category=backend'), 1, 1, {0: 'valid'})
        with self.assertRaises(ValueError):
            trace_accounting.account(value[:-1], 1, 1, {0: 'valid'})
        with self.assertRaises(ValueError):
            trace_accounting.account(value, 2, 1, {0: 'valid'})

    def test_out_of_order_or_duplicate_native_events_do_not_count(self):
        value = trace('input=0 event=begin', 'phase=first', 'role=0 general=begin',
                      'native=generate-enter', 'native=guard-enter', 'native=tokenize-enter',
                      'role=0 general=ok origin=UncalibratedModel attempts=1', 'phase=end', 'input=0 event=end')
        self.assertEqual(trace_accounting.account(value, 1, 1, {0: 'valid'})['full_paths'], 0)
        duplicate = value.replace(b'native=guard-enter', b'native=guard-enter\nFDEC315 native=guard-enter')
        self.assertEqual(trace_accounting.account(duplicate, 1, 1, {0: 'valid'})['full_paths'], 0)

    def test_partial_prefix_and_explicit_unrun_are_preserved(self):
        first = trace('input=0 event=begin', 'phase=first', 'role=0 general=begin',
                      'native=guard-enter', 'native=tokenize-enter', 'native=generate-enter',
                      'role=0 general=ok origin=UncalibratedModel attempts=1', 'phase=end', 'input=0 event=end')
        interrupted = first + b'FDEC315 input=1 event=begin\nFDEC315 phase=fi'
        result = trace_accounting.account_prefix(interrupted, 1, 3, {0: 'valid'})
        self.assertEqual((result['completed'], result['full_paths'], result['unconfirmed']), (1, 1, 2))
        self.assertTrue(result['trailing_partial'])
        second = trace('input=1 event=begin', 'phase=first', 'role=0 general=begin',
                       'role=0 general=error category=backend', 'phase=end', 'input=1 event=end')
        result = trace_accounting.account_prefix(first + second, 1, 3, {0: 'valid', 1: 'error'}, {2})
        self.assertEqual((result['completed'], result['full_paths'], result['explicit_unrun'], result['unconfirmed']),
                         (2, 1, 1, 0))
        with self.assertRaises(ValueError):
            trace_accounting.account_prefix(first, 1, 3, {0: 'valid'}, {2})
        with self.assertRaises(ValueError):
            trace_accounting.account_prefix(b'', True, 3, {})

    def test_complete_prefix_with_extra_or_truncated_telemetry_fails_closed(self):
        first = trace('input=0 event=begin', 'phase=first', 'role=0 general=begin',
                      'native=guard-enter', 'native=tokenize-enter', 'native=generate-enter',
                      'role=0 general=ok origin=UncalibratedModel attempts=1', 'phase=end', 'input=0 event=end')
        for tail in (b'FDEC315 input=1 event=begin\n', b'FDEC315 phase=bogus\n', b'FDEC315 phase=fi'):
            with self.subTest(tail=tail):
                result = trace_accounting.account_prefix(first + tail, 1, 1, {0: 'valid'})
                self.assertEqual((result['completed'], result['full_paths'], result['unconfirmed']), (0, 0, 1))
                self.assertTrue(result['malformed_prefix'])

    def test_fallback_before_retry_and_truncated_unrun_tail(self):
        value = trace('input=0 event=begin', 'phase=first', 'role=0 general=begin',
                      'role=0 general=ok origin=SafeFallback attempts=1', 'role=1 general=begin',
                      'role=1 general=error category=context', 'phase=retry',
                      'role=0 general=begin', 'native=guard-enter', 'native=tokenize-enter', 'native=generate-enter',
                      'role=0 general=ok origin=UncalibratedModel attempts=1',
                      'role=1 general=begin', 'native=guard-enter', 'native=tokenize-enter', 'native=generate-enter',
                      'role=1 general=ok origin=UncalibratedModel attempts=1', 'phase=restore',
                      'phase=end', 'input=0 event=end')
        result = trace_accounting.account(value, 3, 1, {0: 'valid'})
        self.assertEqual((result['full_paths'], result['fallbacks'], result['retries']), (1, 1, 1))
        error = trace('input=0 event=begin', 'phase=first', 'role=0 general=begin',
                      'role=0 general=error category=backend', 'phase=end', 'input=0 event=end')
        partial = trace_accounting.account_prefix(error + b'FDEC315 input=1 event=be', 1, 2, {0: 'error'}, {1})
        self.assertEqual((partial['completed'], partial['explicit_unrun'], partial['unconfirmed']), (1, 0, 1))


if __name__ == '__main__':
    unittest.main()
