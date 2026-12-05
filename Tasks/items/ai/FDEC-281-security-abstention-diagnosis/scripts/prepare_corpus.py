#!/usr/bin/env python3
"""Normalize the protected invented corpus with the compatible Python binding."""
import hashlib
import json
import os
import resource
import stat
import struct
import sys
from pathlib import Path
ROOT=Path('/root/fdec281-security-20261205')
OLD=Path('/root/fdec280-full-v4-20261205')
PRIVATE=Path('/root/fdec279-private-v3-20261205')
WRAPPER_SHA='f9ce121a4499f6d039333d761c428a3a52c40c6a999af0e8e9bc7bf9fec319ab'

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def directory(path):
    info=path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700 or path.resolve(strict=True)!=path:
        raise RuntimeError('invalid private directory')
def read(path):
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077: raise RuntimeError('invalid private file')
    return path.read_bytes()
def write(path,data):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f: f.write(data)

def main():
    os.umask(0o077); resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    if os.geteuid()!=0 or sys.argv[1:] not in (['--before'],['--after']): raise RuntimeError('invalid invocation')
    for path in (Path('/root'),ROOT,OLD,PRIVATE,PRIVATE/'pkg-private',PRIVATE/'pkg-private/fdemailclassifier'): directory(path)
    if os.path.lexists(PRIVATE/'pkg-private/fdemailclassifier/__pycache__'): raise RuntimeError('unexpected bytecode cache')
    before=json.loads(read(OLD/'verification-before-final.json')); after=json.loads(read(OLD/'verification-after.json'))
    if before.get('stage')!='before' or after.get('stage')!='after' or before.get('phase')!='complete' or after.get('phase')!='complete': raise RuntimeError('old verification incomplete')
    if any(before.get(k)!=after.get(k) for k in ('corpus_sha256','runtime_sha256','wrapper_raw_sha256','wrapper_normalized_sha256')): raise RuntimeError('old verification differs')
    corpus=read(OLD/'corpus.json')
    if hashlib.sha256(corpus).hexdigest()!=before['corpus_sha256']: raise RuntimeError('corpus mismatch')
    data=json.loads(corpus); rows=data['rows']
    if data.get('source')!='newly_invented' or data.get('schema')!='fdec-artificial-safety-smoke/v1' or len(rows)!=24 or [r.get('index') for r in rows]!=list(range(24)):
        raise RuntimeError('corpus scope mismatch')
    package=PRIVATE/'pkg-private'; wrapper=package/'fdemailclassifier/__init__.py'; extension=package/'fdemailclassifier/_native.so'
    wrapper_bytes=read(wrapper); read(extension)
    if hashlib.sha256(wrapper_bytes).hexdigest()!=before['wrapper_raw_sha256'] or hashlib.sha256(wrapper_bytes.replace(b'\r\n',b'\n')).hexdigest()!=WRAPPER_SHA or sha(extension)!=before['runtime_sha256']:
        raise RuntimeError('runtime mismatch')
    sys.path.insert(0,str(package)); import fdemailclassifier as fdec
    if Path(fdec.__file__).resolve()!=wrapper or Path(fdec._native.__file__).resolve()!=extension: raise RuntimeError('unexpected runtime import')
    encoded=[]
    for row in rows:
        item=fdec.prepare_fields(row['subject'],row['body'],html=False)
        if item.subject_truncated or item.body_truncated: raise RuntimeError('unexpected truncation')
        encoded.append(json.dumps({'body':item.body,'subject':item.subject},sort_keys=True,separators=(',',':'),ensure_ascii=False).encode('utf-8'))
    payload=b'FDCOR01\0'+struct.pack('<I',len(encoded))+b''.join(struct.pack('<I',len(item))+item for item in encoded)
    digest=hashlib.sha256(payload).hexdigest()
    if sys.argv[1]=='--before':
        write(ROOT/'corpus.bin',payload); write(ROOT/'corpus.sha256',(digest+'\n').encode('ascii'))
    elif read(ROOT/'corpus.bin')!=payload or read(ROOT/'corpus.sha256')!=(digest+'\n').encode('ascii'):
        raise RuntimeError('diagnostic corpus changed')
    print('Compatible binding normalized the protected invented corpus.')

if __name__=='__main__': main()
