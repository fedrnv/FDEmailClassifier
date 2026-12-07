#!/usr/bin/env python3
"""Synthetic checks for default/private executable tuple isolation."""
import unittest
import build_binding


class BindingTests(unittest.TestCase):
    def test_exact_selected_identities(self):
        identities = [b'a' * 64, b'b' * 64, b'c' * 64]
        default = b'public technical executable'
        private = b'private test executable ' + b' '.join(identities)
        self.assertTrue(build_binding.verify(default, private, identities))
        for bad_default, bad_private, bad_identities in (
            (default + identities[0], private, identities),
            (default, private.replace(identities[1], b'x' * 64), identities),
            (default, private, [identities[0]] * 3),
            (default, private, identities[:2]),
            (default, private, [b'g' * 64, *identities[1:]]),
            (b'', private, identities),
        ):
            with self.assertRaises(ValueError):
                build_binding.verify(bad_default, bad_private, bad_identities)


if __name__ == '__main__':
    unittest.main()
