#!/usr/bin/env python3
"""Synthetic checks for retained partial case records."""
import unittest
import json
import case_io
import case_accounting
import test_case_accounting


class CaseIOTests(unittest.TestCase):
    def test_complete_and_partial_prefixes_are_distinct(self):
        complete = case_io.parse_prefix(b'{"kind":"start"}\n{"kind":"request"}\n')
        self.assertEqual(len(complete['records']), 2)
        self.assertFalse(complete['trailing_partial'])
        partial = case_io.parse_prefix(b'{"kind":"start"}\n{"kind":"requ')
        self.assertEqual(len(partial['records']), 1)
        self.assertTrue(partial['trailing_partial'])
        self.assertFalse(partial['invalid'])

    def test_malformed_or_ambiguous_line_stops_at_prefix(self):
        for data in (b'{"ok":1}\n{bad}\n{"late":2}\n', b'{"ok":1}\n{"x":1,"x":2}\n',
                     b'{"ok":1}\n\n', b'{"ok":1}\n[]\n', b'{"ok":1}\n{"bad":NaN}\n'):
            with self.subTest(data=data):
                result = case_io.parse_prefix(data)
                self.assertEqual(len(result['records']), 1)
                self.assertTrue(result['invalid'])
        with self.assertRaises(ValueError):
            case_io.parse_prefix(b'x' * (case_io.MAX_BYTES + 1))

    def test_extra_complete_records_are_not_ignored(self):
        result = case_io.parse_prefix(b'{}\n' * (case_io.MAX_RECORDS + 1))
        self.assertEqual(len(result['records']), case_io.MAX_RECORDS)
        self.assertTrue(result['invalid'])
        self.assertEqual(result['complete_lines'], case_io.MAX_RECORDS + 1)

    def test_deep_or_nonfinite_nested_json_preserves_prefix(self):
        for bad in (b'{"nested":{"bad":Infinity}}', b'{"bad":1e999}',
                    b'{"deep":' + b'[' * 2000 + b'0' + b']' * 2000 + b'}'):
            result = case_io.parse_prefix(b'{"ok":1}\n' + bad + b'\n')
            self.assertEqual(result['records'], [{'ok': 1}])
            self.assertTrue(result['invalid'])

    def test_complete_case_followed_by_bad_tail_is_never_pairable(self):
        corpus, rows, log = test_case_accounting.fixture()
        data = b''.join(json.dumps(row).encode() + b'\n' for row in rows)
        report, _ = case_io.account_prefix('small', data, log, corpus, json.loads, case_accounting.account)
        self.assertTrue(report['case_complete'])
        self.assertTrue(report['full_path_pairing_eligible'])
        for suffix in (b'{"partial":', b'{bad}\n'):
            report, private = case_io.account_prefix('small', data + suffix, log, corpus, json.loads, case_accounting.account)
            self.assertFalse(report['case_complete'])
            self.assertFalse(report['pairing_eligible'])
            self.assertFalse(report['full_path_pairing_eligible'])
            self.assertEqual(len(private), 24)


if __name__ == '__main__':
    unittest.main()
