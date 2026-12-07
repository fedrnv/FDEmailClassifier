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
        line = f'test {parser.NAME} ... ok\n'
        summary = 'test result: ok. 1 passed; 0 failed; 0 ignored; 500 filtered out; finished in 1.0s\n'
        self.assertEqual(parser.parse(line + summary)['passed'], 1)
        for value in (summary, line + line + summary, line + summary.replace('1 passed', '0 passed'),
                      line.replace('... ok', '... FAILED') + summary):
            with self.assertRaises(ValueError):
                parser.parse(value)


if __name__ == '__main__':
    unittest.main()
