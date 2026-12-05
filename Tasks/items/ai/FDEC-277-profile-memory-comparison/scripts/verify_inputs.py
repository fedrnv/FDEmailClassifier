#!/usr/bin/env python3
"""Recheck original artifacts and existing private synthetic fixture bindings."""
import importlib.util
import json
from pathlib import Path

DATA = Path('/root/fdec272-release-20261205')
source = DATA / 'source/Tasks/items/ai/FDEC-272-private-runtime-memory-comparison/scripts/prepare_fixtures.py'
spec = importlib.util.spec_from_file_location('fixture_identity', source)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
values = module.identities()
module.verify_inputs(values)
for fmt, roles in values.items():
    directory = DATA / ('cache-' + fmt)
    manifest = json.loads((directory / 'manifest.bin').read_bytes())
    found = set()
    for entry in manifest['files']:
        role = module.PATH_ROLES.get(entry['path'])
        if role:
            if role in found:
                raise RuntimeError('duplicate fixture role')
            found.add(role)
            original, digest, size = roles[role]
            if entry['sha256'] != digest or entry['size'] != size:
                raise RuntimeError('fixture input identity mismatch')
            target = directory / (digest + '.gguf')
            module.secure_file(target)
            if target.stat().st_ino != original.stat().st_ino or target.stat().st_dev != original.stat().st_dev:
                raise RuntimeError('fixture is not linked to verified input')
    if found != set(roles):
        raise RuntimeError('fixture roles incomplete')
print('All nine original and quantized files and fixture links verified.')
