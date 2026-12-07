#!/usr/bin/env python3
"""Synthetic positive-control manifest and output binding tests."""
import hashlib
import json
import unittest
from unittest import mock
import positive_control


class PositiveControlTests(unittest.TestCase):
    def test_exact_outputs_and_manifest(self):
        contents = [b'general', b'security', json.dumps({'kind': 'invented'}).encode() + b'\n']
        manifest = ''.join(hashlib.sha256(data).hexdigest() + '  ' + str(path) + '\n'
                           for path, data in zip(positive_control.FILES, contents)).encode('ascii')
        pin = hashlib.sha256(manifest).hexdigest()
        parser = mock.Mock()
        self.assertTrue(positive_control.verify(manifest, contents, pin, parser))
        parser.check.assert_called_once_with('general', 'security', [{'kind': 'invented'}])
        for bad_manifest, bad_contents, bad_pin in ((manifest, [b'changed', *contents[1:]], pin),
                                                    (manifest, contents, 'f' * 64),
                                                    (manifest + b'extra\n', contents, pin)):
            with self.assertRaises(ValueError):
                positive_control.verify(bad_manifest, bad_contents, bad_pin, parser)


if __name__ == '__main__':
    unittest.main()
