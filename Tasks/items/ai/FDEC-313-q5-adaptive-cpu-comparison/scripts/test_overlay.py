#!/usr/bin/env python3
"""Check diagnostic transformations without touching protected inputs."""
import importlib.util
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
SPEC = importlib.util.spec_from_file_location("fdec313_overlay", HERE / "overlay.py")
overlay = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(overlay)


class OverlayTests(unittest.TestCase):
    def test_exact_inputs_and_crlf(self):
        cases = (
            ("crates/core/src/runtime/selected/shared.rs", overlay.rust_route, b"FDEC313 phase=restore_done"),
            ("crates/core/src/inference/native/shim.cpp", overlay.shim, b"FDEC313 cache role="),
            ("crates/core/src/models/selected/tests/shared_binding_tests/quantized_native_tests.rs", overlay.include_probe, b"FDEC-313-q5-adaptive-cpu-comparison/scripts/probe.rs"),
        )
        for name, transform, marker in cases:
            with self.subTest(path=name):
                original = (REPO / name).read_bytes().replace(b"\r\n", b"\n")
                changed = transform(original)
                self.assertIn(marker, changed)
                self.assertEqual(changed, transform(original.replace(b"\n", b"\r\n")))
                with self.assertRaises(ValueError):
                    transform(changed)
                with self.assertRaises(ValueError):
                    transform(b"not a compatible source")

    def test_probe_uses_q5_and_both_adaptive_modes(self):
        source = (HERE / "probe.rs").read_text(encoding="utf-8")
        for marker in ('"format":"Q5_K_M"', 'metadata["q5_sha256"]',
                       'mode == "small" || mode == "adaptive"',
                       'crate::inference::test_shared_output(false)',
                       'email.subject() == subject && email.body() == body'):
            self.assertIn(marker, source)


if __name__ == "__main__":
    unittest.main()
