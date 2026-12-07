#!/usr/bin/env python3
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('boundary_parser', Path(__file__).with_name('technical-boundary-parser.py'))
parser = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parser)


class BoundaryParserTests(unittest.TestCase):
    def test_exact_test_identity_and_status(self):
        name = parser.NAMES[0]
        header = f'test {parser.PREFIX}{name} ...'
        summary = 'test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 200 filtered out; finished in 1.0s'
        good = f'running 1 test\n{header} \nFDEC313 cache role=0 flags=28 ubatch=512\nok\n{summary}\n'
        self.assertTrue(parser.parse(good, name))
        self.assertTrue(parser.parse(f'running 1 test\n{header} ok\n{summary}\n', name))
        for value in (good.replace(name, parser.NAMES[1]), good.replace('\nok\n', '\nFAILED\n'),
                      good.replace('1 passed', '0 passed'), good + good, good.replace('running 1 test', 'running 0 tests')):
            with self.assertRaises(ValueError):
                parser.parse(value, name)


if __name__ == '__main__':
    unittest.main()
