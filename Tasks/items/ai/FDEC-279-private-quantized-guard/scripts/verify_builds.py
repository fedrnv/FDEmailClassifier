#!/usr/bin/env python3
"""Verify source and private/default artifact isolation without exposing hashes."""
import hashlib
import json
from pathlib import Path

ROOT=Path('/root/fdec279-private-v3-20261205'); SOURCE=ROOT/'source'

def sha(data): return hashlib.sha256(data).hexdigest()
identities=json.loads((ROOT/'source-identities.json').read_bytes())
if len(identities)!=74: raise RuntimeError('source inventory incomplete')
for path,digest in identities.items():
    if sha((SOURCE/path).read_bytes().replace(b'\r\n',b'\n'))!=digest:
        raise RuntimeError('candidate source mismatch: '+path)
wrapper=identities['bindings/python/python/fdemailclassifier/__init__.py']
lines=(ROOT/'private-guard.txt').read_text(encoding='ascii').splitlines()
if len(lines)!=7 or lines[0]!='fdec-private-guard/v1': raise RuntimeError('private identity list invalid')
digests=[line.split(' ')[1].encode('ascii') for line in lines[1:]]
for mode in ('default','private'):
    package=ROOT/('pkg-'+mode)/'fdemailclassifier'; binary=(package/'_native.so').read_bytes()
    if sha(binary)!=(ROOT/(mode+'.sha256')).read_text(encoding='ascii').strip(): raise RuntimeError('binary changed')
    if sha((package/'__init__.py').read_bytes().replace(b'\r\n',b'\n'))!=wrapper: raise RuntimeError('wrapper changed')
    if mode=='private' and any(d not in binary for d in digests): raise RuntimeError('private binary identities missing')
    if mode=='default' and any(d in binary for d in digests): raise RuntimeError('private identity leaked into default')
print('Verified 74 candidate source files and isolated private/default packages.')
