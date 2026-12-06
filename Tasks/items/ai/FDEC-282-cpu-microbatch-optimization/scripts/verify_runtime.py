#!/usr/bin/env python3
"""Check that both private packages match the separately bound builds."""
import hashlib
import json
import os
import stat
from pathlib import Path
BASE=Path('/root/fdec282-microbatch-20261205')
OLD=Path('/root/fdec279-private-v3-20261205')

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def private(path):
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077: raise RuntimeError('invalid private file')
def directory(path):
    info=path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700 or path.resolve(strict=True)!=path: raise RuntimeError('invalid private directory')
def main():
    if os.geteuid()!=0: raise RuntimeError('private root required')
    small=BASE/'runtime-small'; old_pkg=OLD/'pkg-private/fdemailclassifier'; small_pkg=small/'pkg-private/fdemailclassifier'
    for path in (Path('/root'),BASE,OLD,OLD/'pkg-private',old_pkg,small,small/'pkg-private',small_pkg): directory(path)
    for package in (old_pkg,small_pkg):
        if os.path.lexists(package/'__pycache__'): raise RuntimeError('unexpected bytecode cache')
    before=BASE/'build-before.json'; private(before); b=json.loads(before.read_bytes())
    if b.get('stage')!='before' or b.get('phase')!='complete' or b.get('small_cpu_ubatch') is not True: raise RuntimeError('build verification incomplete')
    paths=(old_pkg/'_native.so',small_pkg/'_native.so',old_pkg/'__init__.py',small_pkg/'__init__.py',OLD/'private-guard.txt',small/'private.sha256')
    for path in paths: private(path)
    if sha(paths[0])!=b['baseline_sha256'] or sha(paths[1])!=b['small_sha256'] or sha(paths[4])!=b['guard_sha256']:
        raise RuntimeError('runtime build binding mismatch')
    if sha(paths[2])!=sha(paths[3]) or paths[5].read_text(encoding='ascii').strip()!=b['small_sha256']:
        raise RuntimeError('runtime package mismatch')
    after=BASE/'build-after.json'
    if os.path.lexists(after):
        private(after); a=json.loads(after.read_bytes())
        if a.get('stage')!='after' or {k:v for k,v in a.items() if k!='stage'}!={k:v for k,v in b.items() if k!='stage'}:
            raise RuntimeError('after build verification mismatch')
    print('Private baseline and small-microbatch packages match their builds.')
if __name__=='__main__': main()
