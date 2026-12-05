#!/usr/bin/env python3
"""Prepare private and default runtime packages without disclosing identities."""
import hashlib
import os
import shutil
from pathlib import Path

ROOT=Path('/root/fdec279-private-v3-20261205')
SOURCE=ROOT/'source/bindings/python/python/fdemailclassifier'

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

os.umask(0o077)
lines=(ROOT/'private-guard.txt').read_text(encoding='ascii').splitlines()
if lines[0]!='fdec-private-guard/v1' or len(lines)!=7: raise RuntimeError('invalid guard input')
identities=[line.split(' ')[1].encode('ascii') for line in lines[1:]]
private=ROOT/'private_native.so'; default=ROOT/'target/release/lib_native.so'
pbytes=private.read_bytes(); dbytes=default.read_bytes()
if any(digest not in pbytes for digest in identities): raise RuntimeError('private identities not embedded')
if any(digest in dbytes for digest in identities): raise RuntimeError('private identities leaked into default artifact')
for mode,path in (('private',private),('default',default)):
    package=ROOT/('pkg-'+mode)/'fdemailclassifier'; package.mkdir(mode=0o700,parents=True)
    shutil.copyfile(SOURCE/'__init__.py',package/'__init__.py')
    shutil.copyfile(path,package/'_native.so')
    (ROOT/(mode+'.sha256')).write_text(sha(package/'_native.so')+'\n',encoding='ascii')
print('Prepared isolated packages; private identities absent from default binary.')
