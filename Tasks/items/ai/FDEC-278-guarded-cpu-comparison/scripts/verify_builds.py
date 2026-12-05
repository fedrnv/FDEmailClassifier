#!/usr/bin/env python3
"""Verify published source, packages and native build configuration."""
import hashlib
import json
from pathlib import Path

ROOT=Path('/root/fdec278-cpu-v2-20261205')
BUILD=Path('/root/fdec278-cpu-20261205/target/release/build')
SOURCE=Path('/root/fdec276-profile-20261205/source')

def sha(data): return hashlib.sha256(data).hexdigest()

identities=json.loads((ROOT/'source-identities.json').read_bytes())
if len(identities)!=73: raise RuntimeError('source inventory incomplete')
for path,digest in identities.items():
    if sha((SOURCE/path).read_bytes().replace(b'\r\n',b'\n'))!=digest:
        raise RuntimeError('source mismatch: '+path)
wrapper=identities['bindings/python/python/fdemailclassifier/__init__.py']
for mode,digest in (('baseline','a6ec6dd9e6266cbe1eb0b0de129601d93715fc7cb39aa898630465df9a626521'),
                    ('avx2','f3f0b59fd235840f3af39fa358582ffdaedc329b3d8654d4f44176f70a6330e1')):
    package=ROOT/('pkg-'+mode)/'fdemailclassifier'
    if sha((package/'_native.so').read_bytes())!=digest or sha((package/'__init__.py').read_bytes().replace(b'\r\n',b'\n'))!=wrapper:
        raise RuntimeError('runtime package identity mismatch')
for mode,name in (('baseline','fdemailclassifier-core-b0db384d30c00066'),('avx2','fdemailclassifier-core-e33c37147996a281')):
    cache=(BUILD/name/'out/fdec-native-build/CMakeCache.txt').read_text(encoding='utf-8')
    expected='OFF' if mode=='baseline' else 'ON'
    for flag in ('AVX','AVX2','FMA','F16C','BMI2'):
        if f'GGML_{flag}:BOOL={expected}' not in cache: raise RuntimeError('CPU feature setting mismatch')
    for flag in ('OPENMP','CPU_REPACK','AVX512'):
        if f'GGML_{flag}:BOOL=OFF' not in cache: raise RuntimeError('unexpected backend setting')
print('Verified all 73 source files, both runtime packages and native CPU configuration.')
