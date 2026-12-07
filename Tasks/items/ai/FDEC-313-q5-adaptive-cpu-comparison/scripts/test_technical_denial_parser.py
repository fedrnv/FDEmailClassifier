#!/usr/bin/env python3
"""Synthetic parser controls for a single Rust denial test."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('denial_parser', Path(__file__).with_name('technical-denial-parser.py'))
parser = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parser)


class DenialParserTests(unittest.TestCase):
    def test_requires_exactly_one_success(self):
        header = f'running 1 test\ntest {parser.NAME} ... \n'
        cache = ''.join(f'FDEC313 cache role={role} flags=28 ubatch=512\n' for role in (0,1,0,1,2,0,2,1,2,0,1,2))
        summary = 'test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 500 filtered out; finished in 1.0s\n'
        good = header + cache + 'ok\n' + summary
        self.assertEqual(parser.parse(good)['passed'], 1)
        for value in (summary, header + cache + cache + 'ok\n' + summary,
                      good.replace('1 passed', '0 passed'), good.replace('\nok\n', '\nFAILED\n'),
                      good.replace('role=0 flags=28', 'role=2 flags=28', 1)):
            with self.assertRaises(ValueError):
                parser.parse(value)


if __name__ == '__main__':
    unittest.main()
