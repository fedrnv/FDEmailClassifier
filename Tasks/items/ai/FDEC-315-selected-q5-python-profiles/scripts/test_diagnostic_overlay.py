import hashlib
from pathlib import Path
import unittest
import diagnostic_overlay

ROOT = Path(__file__).resolve().parents[5]
SHARED = ROOT / 'crates/core/src/runtime/selected/shared.rs'
NATIVE = ROOT / 'crates/core/src/inference/native.rs'


class DiagnosticOverlayTests(unittest.TestCase):
    def test_exact_published_sources_and_static_markers(self):
        shared = diagnostic_overlay.shared(SHARED.read_bytes())
        native = diagnostic_overlay.native(NATIVE.read_bytes())
        self.assertEqual(hashlib.sha256(shared).hexdigest(),
                         'ccb4415755c73488388c72d10d7a1f9151fbbda122666fce1b2b892026561ae9')
        self.assertEqual(hashlib.sha256(native).hexdigest(),
                         'adacbc19f03af7430c3b544ba59bd7083436178f54004cbd11e3d42838c9734a')
        for marker in (b'general=begin', b'general=ok', b'general=error', b'security=begin',
                       b'security={}', b'compose=fallback-833', b'compose=fallback-1234',
                       b'phase=first', b'phase=retry', b'phase=restore', b'phase=end'):
            self.assertIn(marker, shared)
        for marker in (b'guard=denied', b'native=guard-enter', b'native=tokenize-enter',
                       b'native=generate-enter', b'native=security-enter'):
            self.assertIn(marker, native)

    def test_mutated_or_already_transformed_sources_fail_closed(self):
        for transform, path in ((diagnostic_overlay.shared, SHARED), (diagnostic_overlay.native, NATIVE)):
            original = path.read_bytes()
            with self.assertRaises(ValueError):
                transform(original + b'\n// unexpected\n')
            with self.assertRaises(ValueError):
                transform(transform(original))


if __name__ == '__main__':
    unittest.main()
