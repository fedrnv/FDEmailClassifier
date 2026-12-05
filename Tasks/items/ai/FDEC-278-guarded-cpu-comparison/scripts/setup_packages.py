#!/usr/bin/env python3
"""Create isolated packages with checked normal release extensions."""
import hashlib
import os
import shutil
from pathlib import Path

ROOT=Path('/root/fdec278-cpu-v2-20261205')
SOURCE=Path('/root/fdec276-profile-20261205/source/bindings/python/python/fdemailclassifier')
BASE_SHA='a6ec6dd9e6266cbe1eb0b0de129601d93715fc7cb39aa898630465df9a626521'
AVX_SHA='f3f0b59fd235840f3af39fa358582ffdaedc329b3d8654d4f44176f70a6330e1'

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

os.umask(0o077)
for mode, binary, digest in (
    ('baseline', SOURCE/'_native.so', BASE_SHA),
    ('avx2', Path('/root/fdec278-cpu-20261205/target/release/lib_native.so'), AVX_SHA)):
    if sha(binary) != digest:
        raise RuntimeError('unexpected binary identity')
    target=ROOT/('pkg-'+mode)/'fdemailclassifier'
    target.mkdir(mode=0o700,parents=True)
    shutil.copyfile(SOURCE/'__init__.py',target/'__init__.py')
    shutil.copyfile(binary,target/'_native.so')
    (ROOT/(mode+'.sha256')).write_text(digest+'\n',encoding='ascii')
print('Prepared both checked normal CPU packages.')
