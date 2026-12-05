#!/usr/bin/env python3
"""Preserve the same invented corpus across the corrected harness."""
import hashlib
import os
import stat
import sys
from pathlib import Path
ROOT=Path('/root/fdec280-full-v4-20261205'); OLD=Path('/root/fdec280-full-v2-20261205')
if os.geteuid()!=0: raise RuntimeError('private root required')
for path in (Path('/root'),ROOT,ROOT/'cases'):
    info=path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700 or path.resolve(strict=True)!=path:
        raise RuntimeError('private output directory invalid')
if os.path.lexists(ROOT/'__pycache__'): raise RuntimeError('unexpected harness bytecode cache')
sys.path.insert(0,str(ROOT))
from full_case import secure_output_directory
os.umask(0o077); secure_output_directory()
info=OLD.lstat()
if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700 or OLD.resolve(strict=True)!=OLD:
    raise RuntimeError('old private root invalid')
for name in ('corpus.json','corpus.sha256'):
    path=OLD/name; info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077:
        raise RuntimeError('old corpus permissions invalid')
data=(OLD/'corpus.json').read_bytes(); expected=(OLD/'corpus.sha256').read_text(encoding='ascii').strip()
if len(data)>262144 or hashlib.sha256(data).hexdigest()!=expected: raise RuntimeError('old corpus changed')
for name,value in (('corpus.json',data),('corpus.sha256',(expected+'\n').encode('ascii'))):
    fd=os.open(ROOT/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f: f.write(value)
print('Preserved the same protected invented corpus for the corrected harness.')
