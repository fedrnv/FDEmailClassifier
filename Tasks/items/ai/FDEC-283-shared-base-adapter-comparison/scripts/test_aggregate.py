#!/usr/bin/env python3
"""Exercise binary accounting and feature comparison on artificial records."""
import importlib.util
import math
import struct
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('aggregate', Path(__file__).with_name('aggregate.py'))
aggregate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aggregate)


def fixture():
    result = bytearray(b'FDLORA1\0' + struct.pack('<Q', 300))
    result += struct.pack('<IiIff', 0, 0, 2, 1.0, 2.0)
    records = [(i, role, 0) for i in range(24) for role in (0, 1)] + [(0, role, 1) for role in (0, 1, 0, 1)]
    for sample, role, iteration in records:
        result += struct.pack('<IIIiIIQ', sample, role, iteration, 0, 1, 2, 10) + b'{}'
    result += struct.pack('<IiIff', 1, 0, 2, 1.0, 2.0)
    return result


class AggregateTests(unittest.TestCase):
    def test_complete_order_and_features(self):
        result = aggregate.parse_binary(fixture())
        self.assertEqual(len(result['records']), 52)
        self.assertTrue(aggregate.security_diff(result['first'], result['last'])['within_0_002'])

    def test_truncation_and_wrong_order_fail(self):
        data = fixture()
        with self.assertRaises(RuntimeError):
            aggregate.parse_binary(data[:-1])
        # Header 16 bytes plus first security record 20 bytes: first sample.
        struct.pack_into('<I', data, 36, 4)
        with self.assertRaises(RuntimeError):
            aggregate.parse_binary(data)

    def test_nonfinite_security_fails(self):
        data = fixture()
        struct.pack_into('<f', data, 28, math.nan)
        with self.assertRaises(RuntimeError):
            aggregate.parse_binary(data)

    def test_security_difference_is_not_hidden(self):
        result = aggregate.security_diff((0, (1.0, 2.0)), (0, (1.0, 2.1)))
        self.assertFalse(result['within_0_002'])
        self.assertFalse(aggregate.security_diff((3, ()), (0, (1.0,)))['comparable'])
        self.assertFalse(aggregate.security_diff((0, (1.0,)), (0, (1.0,)), 1024)['comparable'])


if __name__ == '__main__':
    unittest.main()
