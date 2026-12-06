#!/usr/bin/env python3
"""Exercise atomic receiver publication without private model files."""
import hashlib
import importlib.util
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('stage_adapters', Path(__file__).with_name('stage_adapters.py'))
stage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stage)


class Input:
    def __init__(self, value):
        self.buffer = io.BytesIO(value)


class StagingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='fdec283-stage-test-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.root.chmod(0o700)
        self.manifest = self.root / 'manifest.bin'
        self.manifest.write_bytes(b'fake manifest')
        self.manifest.chmod(0o600)
        self.payload = b'invented test adapter bytes'
        self.record = ('adapter', len(self.payload), hashlib.sha256(self.payload).hexdigest())

    def receive(self, data, record=None):
        with patch.object(stage, 'ROOT', self.root), patch.object(stage, 'REMOTE_MANIFEST', self.manifest), \
             patch.object(stage, 'manifest', return_value={'833': record or self.record}), \
             patch.object(sys, 'stdin', Input(data)):
            stage.receive('833')

    def assert_no_temp(self):
        self.assertEqual(list(self.root.glob('incoming-*')), [])

    def test_publishes_only_verified_bytes(self):
        self.receive(self.payload)
        self.assertEqual((self.root / 'adapter-833.gguf').read_bytes(), self.payload)
        self.assert_no_temp()

    def test_bad_or_truncated_data_never_publishes(self):
        for data in (self.payload[:-1], b'x' * len(self.payload), self.payload + b'x'):
            with self.assertRaises(RuntimeError):
                self.receive(data)
            self.assertFalse((self.root / 'adapter-833.gguf').exists())
            self.assert_no_temp()

    def test_existing_destination_is_unchanged(self):
        target = self.root / 'adapter-833.gguf'
        target.write_bytes(b'existing')
        with self.assertRaises(FileExistsError):
            self.receive(self.payload)
        self.assertEqual(target.read_bytes(), b'existing')
        self.assert_no_temp()


if __name__ == '__main__':
    unittest.main()
