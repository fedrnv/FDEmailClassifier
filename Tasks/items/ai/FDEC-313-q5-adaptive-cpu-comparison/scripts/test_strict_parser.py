#!/usr/bin/env python3
"""Synthetic negative check for parser source pinning."""
import hashlib
import unittest
import strict_parser


class ParserPinTests(unittest.TestCase):
    def test_modified_bytes_rejected(self):
        data = b'synthetic parser bytes'
        expected = hashlib.sha256(data).hexdigest()
        self.assertEqual(strict_parser.check_data(data, expected), data)
        with self.assertRaises(RuntimeError):
            strict_parser.check_data(data + b'!', expected)
        with self.assertRaises(RuntimeError):
            strict_parser.check_data(data, '0' * 64)


if __name__ == '__main__':
    unittest.main()
