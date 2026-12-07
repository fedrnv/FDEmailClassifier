#!/usr/bin/env python3
"""Synthetic lock parsing for offline dependency staging."""
import unittest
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


if __name__ == '__main__':
    unittest.main()
