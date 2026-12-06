#!/usr/bin/env python3
"""Check observer insertion and fail-closed source anchors."""
import importlib.util
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parents[4]
spec = importlib.util.spec_from_file_location('observer',here/'instrument.py')
observer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(observer)
shim = (root/'crates/core/src/inference/native/shim.cpp').read_bytes()
parent = (root/'crates/core/src/models/selected/tests/shared_binding_tests/quantized_native_tests.rs').read_bytes()
changed = observer.transform_shim(shim)
included = observer.transform_parent(parent)
assert changed.count(b'fdec307_q5_callback') == 2
assert changed.count(b'fdec307_q5_take_nodes') == 1
assert b'GGML_OP_MUL_MAT' in changed and b'GGML_TYPE_Q5_K' in changed
assert included.count(b'FDEC-307-synthetic-q5-k-native/scripts/probe.rs') == 1
for transform, source in ((observer.transform_shim,shim),(observer.transform_parent,parent)):
    for bad in (b'unexpected source',transform(source)):
        try:
            transform(bad)
        except ValueError:
            pass
        else:
            raise AssertionError('unsafe observer source accepted')
print('PASS: narrow private observer and duplicate rejection')
