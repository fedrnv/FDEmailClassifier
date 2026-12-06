#!/usr/bin/env python3
"""Smoke-test the optional native extension without opening a model."""
import importlib.util
from pathlib import Path

binary=Path('/root/fdec304-q8kv-v3-20261206/target/release/lib_native.so')
spec=importlib.util.spec_from_file_location('_native',binary)
if spec is None or spec.loader is None:
    raise RuntimeError('native extension loader unavailable')
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
if not callable(module.open_classifier) or not callable(module.validate_result):
    raise RuntimeError('native API missing')
if any(name.startswith('_synthetic_') for name in dir(module)):
    raise RuntimeError('synthetic exports in normal extension')
try:
    module.validate_result('{}')
except ValueError:
    pass
else:
    raise RuntimeError('invalid result unexpectedly accepted')
print('Python CPU Q8 extension imports and rejects invalid result')
