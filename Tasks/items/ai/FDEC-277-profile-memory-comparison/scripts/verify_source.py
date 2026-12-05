#!/usr/bin/env python3
"""Check previously tested source and binary identities without model data."""
import hashlib
import json
from pathlib import Path

ROOT = Path('/root/fdec277-profile-v2-20261205')
SOURCE = Path('/root/fdec276-profile-20261205/source')

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

identities = json.loads((ROOT / 'source-identities.json').read_bytes())
if len(identities) != 14:
    raise RuntimeError('source identity set incomplete')
for relative, expected in identities.items():
    file = (SOURCE.parent / 'measure_synthetic_memory.py') if relative.endswith('/measure_synthetic_memory.py') else (SOURCE / relative)
    actual = hashlib.sha256(file.read_bytes().replace(b'\r\n', b'\n')).hexdigest()
    if actual != expected:
        raise RuntimeError('candidate source identity mismatch: ' + relative)
if sha(SOURCE / 'bindings/python/python/fdemailclassifier/_native.so') != 'a6ec6dd9e6266cbe1eb0b0de129601d93715fc7cb39aa898630465df9a626521':
    raise RuntimeError('release extension mismatch')
if sha(Path('/root/fdec276-profile-20261205/source.tar')) != 'b6d924dbe1f7deb57125da537457be97212716315bd93c83f457641c16b96868':
    raise RuntimeError('source archive mismatch')
print('Published candidate identities, tested source archive and normal extension verified.')
