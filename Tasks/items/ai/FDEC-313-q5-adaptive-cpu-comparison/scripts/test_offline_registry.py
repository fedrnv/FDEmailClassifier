#!/usr/bin/env python3
"""Synthetic lock parsing for offline dependency staging."""
import hashlib
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock
import offline_registry


class OfflineRegistryTests(unittest.TestCase):
    def test_extracts_only_exact_registry_checksums(self):
        text = ('version = 4\n[[package]]\nname = "demo"\nversion = "1.2.3"\n'
                'source = "registry+https://github.com/rust-lang/crates.io-index"\n'
                'checksum = "' + 'a' * 64 + '"\n[[package]]\nname = "local"\nversion = "1.0.0"\n').encode()
        self.assertEqual(offline_registry.locked_crates(text), {'demo-1.2.3.crate': 'a' * 64})
        for bad in (text.replace(b'registry+https://github.com/rust-lang/crates.io-index', b'git+https://example.com/x'),
                    text.replace(b'name = "demo"', b'name = "../demo"'),
                    text.replace(b'a' * 64, b'g' * 64), text + text.split(b'[[package]]')[1].join([b'[[package]]', b''])):
            with self.assertRaises((ValueError, KeyError)):
                offline_registry.locked_crates(bad)

    def test_staged_registry_detects_index_and_crate_changes(self):
        crate = b'invented crate archive'
        digest = hashlib.sha256(crate).hexdigest()
        lock = ('version = 4\n[[package]]\nname = "demo"\nversion = "1.2.3"\n'
                'source = "registry+https://github.com/rust-lang/crates.io-index"\n'
                f'checksum = "{digest}"\n').encode()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            registry = root / 'registry'
            index = registry / 'index' / offline_registry.INDEX
            cache = registry / 'cache' / offline_registry.INDEX
            index.mkdir(parents=True)
            cache.mkdir(parents=True)
            (index / 'entry').write_bytes(b'invented index')
            (cache / 'demo-1.2.3.crate').write_bytes(crate)
            def windows_info(path, directory=False):
                info = path.lstat()
                if not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)):
                    raise RuntimeError('invalid test source')
                return info
            with mock.patch.object(offline_registry, 'source_info', side_effect=windows_info), \
                 mock.patch.object(offline_registry.os, 'O_NOFOLLOW', 0, create=True), \
                 mock.patch.object(offline_registry.os, 'O_CLOEXEC', 0, create=True):
                summary = offline_registry.stage(lock, registry, root / 'cargo-home')
                self.assertEqual(offline_registry.verify_staged(lock, root / 'cargo-home'), summary)
                copied = root / 'cargo-home/registry/index' / offline_registry.INDEX / 'entry'
                copied.write_bytes(b'changed index')
                self.assertNotEqual(offline_registry.verify_staged(lock, root / 'cargo-home'), summary)
                copied.write_bytes(b'invented index')
                (root / 'cargo-home/registry/cache' / offline_registry.INDEX / 'demo-1.2.3.crate').write_bytes(b'changed')
                with self.assertRaises(RuntimeError):
                    offline_registry.verify_staged(lock, root / 'cargo-home')


if __name__ == '__main__':
    unittest.main()
