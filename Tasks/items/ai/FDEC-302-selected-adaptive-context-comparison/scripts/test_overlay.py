#!/usr/bin/env python3
"""Check that private diagnostic transforms are narrow and fail closed."""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
spec = importlib.util.spec_from_file_location('fdec302_overlay', HERE/'overlay.py')
overlay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(overlay)

route = (ROOT/'crates/core/src/runtime/selected/shared.rs').read_bytes()
shim = (ROOT/'crates/core/src/inference/native/shim.cpp').read_bytes()
tests = (ROOT/'crates/core/src/models/selected/tests/shared_binding_tests/quantized_native_tests.rs').read_bytes()
probe = (HERE/'probe.rs').read_text('utf-8')
r = overlay.rust_route(route)
s = overlay.shim(shim)
t = overlay.include_probe(tests)
assert r.count(b'FDEC302 phase=') == 8
assert r.count(b'FDEC302 role=') == 3
assert s.count(b'FDEC302 guard ') == 1
assert s.count(b'FDEC302 generation ') == 1
assert s.count(b'FDEC302 decode ') == 2
assert t.count(b'FDEC-302-selected-adaptive-context-comparison/scripts/probe.rs') == 1
assert 'test_shared_output(false)' in probe
assert 'start_shared_adaptive' in probe and 'submit_context_checked' in probe and 'wait_context_checked' in probe
assert '"small" | "large" => (0..24).collect()' in probe
assert '"adaptive" | "long" => vec![24]' in probe
assert 'subject_truncated()' in probe and 'body_truncated()' in probe
for function, original in ((overlay.rust_route, route), (overlay.shim, shim), (overlay.include_probe, tests)):
    try:
        function(function(original))
    except ValueError:
        pass
    else:
        raise AssertionError('duplicate overlay was accepted')
    try:
        function(b'wrong input')
    except ValueError:
        pass
    else:
        raise AssertionError('unexpected source was accepted')
print('PASS: narrow private overlay and mode boundaries')
