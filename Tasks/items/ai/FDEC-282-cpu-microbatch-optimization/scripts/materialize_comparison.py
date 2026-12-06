#!/usr/bin/env python3
"""Prepare private FDEC-280-derived harnesses without modifying prior evidence."""
import hashlib
import json
import os
import errno
import fcntl
import secrets
import shutil
import stat
from pathlib import Path

BASE=Path('/root/fdec282-microbatch-20261205')
OLD=Path('/root/fdec280-full-v4-20261205')
OLD_PRIVATE=Path('/root/fdec279-private-v3-20261205')
SOURCES={
    'full_case.py':'899a3e1ddc56c8495f5b6775b4246aced9e6787672f2e9eaa985a1355d8c1163',
    'preflight.py':'0c9b76fb093e9c901fc0cc28f50a13f49f7eb3d62b88446d8b9bc110aefd1781',
    'run_preflight.py':'1dcb91b9b185209afcedcd73e9369b0ce4a60aee2aa08a93c31bb5ac53434ba6',
    'run_cases.py':'a9b72dbe8924b486a569ac4cafba33e596265b46cd4a9a1828f01ab20d2e2d24',
    'verify_inputs.py':'b2b8669b7dd1695d64f599ad572eb9885f8d195bf2c1b7d4f2fa84bed74b9706',
}
FORMATS=('F16','Q8','Q4')
MODES=('short-small','long-baseline','long-small')

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def directory(path):
    m=path.lstat()
    if not stat.S_ISDIR(m.st_mode) or m.st_uid!=0 or stat.S_IMODE(m.st_mode)!=0o700 or path.resolve(strict=True)!=path:
        raise RuntimeError('invalid private directory')
def regular(path):
    m=path.lstat()
    if not stat.S_ISREG(m.st_mode) or m.st_uid!=0 or stat.S_IMODE(m.st_mode)&0o077: raise RuntimeError('invalid private file')
def load(path):
    regular(path); return json.loads(path.read_bytes())
def write(path,data):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f: f.write(data)
def copy_component(source,target):
    # Never hard-link prior weights into a writable test directory.
    source_fd=os.open(source,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        target_fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        try:
            a,b=os.fstat(source_fd),os.fstat(target_fd)
            if not stat.S_ISREG(a.st_mode) or a.st_uid!=0 or stat.S_IMODE(a.st_mode)&0o077 or (a.st_dev,a.st_ino)==(b.st_dev,b.st_ino):
                raise RuntimeError('invalid independent component')
            try: fcntl.ioctl(target_fd,0x40049409,source_fd)  # Linux FICLONE
            except OSError as exc:
                if exc.errno not in (errno.EOPNOTSUPP,errno.ENOTTY,errno.EXDEV,errno.EINVAL): raise
                with os.fdopen(os.dup(source_fd),'rb') as src, os.fdopen(os.dup(target_fd),'wb') as dst:
                    shutil.copyfileobj(src,dst,1024*1024)
            if os.fstat(target_fd).st_size!=a.st_size: raise RuntimeError('component copy size mismatch')
        finally: os.close(target_fd)
    finally: os.close(source_fd)
def replace(source,old,new):
    if source.count(old)!=1: raise RuntimeError('unexpected upstream harness')
    return source.replace(old,new)

def main():
    os.umask(0o077)
    if os.geteuid()!=0: raise RuntimeError('private root required')
    for path in (Path('/root'),BASE,OLD,OLD/'cases',OLD_PRIVATE,OLD_PRIVATE/'pkg-private',OLD_PRIVATE/'pkg-private/fdemailclassifier'):
        directory(path)
    build=load(BASE/'build-before.json')
    if build.get('stage')!='before' or build.get('phase')!='complete' or build.get('small_cpu_ubatch') is not True or build.get('avx2') is not True:
        raise RuntimeError('private build verification incomplete')
    before=load(OLD/'verification-before-final.json'); after=load(OLD/'verification-after.json')
    if before.get('stage')!='before' or after.get('stage')!='after' or before.get('phase')!='complete' or after.get('phase')!='complete': raise RuntimeError('baseline verification incomplete')
    for key in ('corpus_sha256','runtime_sha256','wrapper_raw_sha256','wrapper_normalized_sha256','manifest_sha256'):
        if before.get(key)!=after.get(key): raise RuntimeError('baseline changed')
    old_corpus=OLD/'corpus.json'; regular(old_corpus)
    if sha(old_corpus)!=before['corpus_sha256']: raise RuntimeError('baseline corpus mismatch')
    for fmt in FORMATS:
        case=OLD/'cases'/(fmt+'.json'); regular(case)
        if sha(case)!=after['case_sha256'][fmt]: raise RuntimeError('baseline case mismatch')
    source={}
    for name,digest in SOURCES.items():
        raw=(OLD/name).read_bytes().replace(b'\r\n',b'\n')
        if hashlib.sha256(raw).hexdigest()!=digest: raise RuntimeError('baseline harness mismatch')
        source[name]=raw.decode('utf-8')
    small=BASE/'runtime-small'; small.mkdir(mode=0o700)
    package=small/'pkg-private'; package.mkdir(mode=0o700)
    module=package/'fdemailclassifier'; module.mkdir(mode=0o700)
    wrapper=OLD_PRIVATE/'pkg-private/fdemailclassifier/__init__.py'; regular(wrapper)
    if sha(wrapper)!=before['wrapper_raw_sha256']: raise RuntimeError('baseline wrapper mismatch')
    extension=BASE/'target-private/release/lib_native.so'; regular(extension)
    guard=OLD_PRIVATE/'private-guard.txt'; regular(guard)
    if sha(extension)!=build['small_sha256'] or sha(OLD_PRIVATE/'pkg-private/fdemailclassifier/_native.so')!=build['baseline_sha256'] or sha(guard)!=build['guard_sha256']:
        raise RuntimeError('private build binding mismatch')
    entries=guard.read_text(encoding='ascii').splitlines()
    if len(entries)!=7 or entries[0]!='fdec-private-guard/v1': raise RuntimeError('private guard mismatch')
    binary=extension.read_bytes()
    if any(line.split(' ')[1].encode('ascii') not in binary for line in entries[1:]): raise RuntimeError('private identities absent')
    write(module/'__init__.py',wrapper.read_bytes()); write(module/'_native.so',binary)
    write(small/'private.sha256',(hashlib.sha256(binary).hexdigest()+'\n').encode('ascii'))
    if sha(module/'_native.so')!=build['small_sha256']: raise RuntimeError('copied runtime mismatch')
    del binary
    # This is wholly invented and contains private randomness so it is not a
    # reproducible individual case in the public repository.
    long_corpus={'schema':'fdec-artificial-safety-smoke/v1','source':'newly_invented','rows':[
        {'index':0,'group':'ordinary','subject':'Synthetic document summary',
         'body':('alpha '*700)+'Reference '+secrets.token_hex(8)+'.'}]}
    long_bytes=json.dumps(long_corpus,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
    for mode in MODES:
        root=BASE/('compare-'+mode); root.mkdir(mode=0o700); (root/'cases').mkdir(mode=0o700)
        corpus=old_corpus.read_bytes() if mode=='short-small' else long_bytes
        write(root/'corpus.json',corpus); write(root/'corpus.sha256',(hashlib.sha256(corpus).hexdigest()+'\n').encode('ascii'))
        for fmt in FORMATS:
            old=OLD/('cache-'+fmt); directory(old); cache=root/('cache-'+fmt); cache.mkdir(mode=0o700)
            manifest=old/'manifest.bin'; regular(manifest)
            if sha(manifest)!=before['manifest_sha256'][fmt]: raise RuntimeError('baseline manifest mismatch')
            for name in ('manifest.bin','description.bin','authority.json'):
                path=old/name; regular(path); write(cache/name,path.read_bytes())
            for item in json.loads(manifest.read_bytes())['files']:
                if item['path']=='classifier.json': continue
                name=item['sha256']+Path(item['path']).suffix; path=old/name
                regular(path)
                if path.stat().st_size!=item['size']: raise RuntimeError('component size mismatch')
                target=cache/name
                if not os.path.lexists(target): copy_component(path,target)
        for name,original in source.items():
            text=replace(original,"ROOT=Path('/root/fdec280-full-v4-20261205')",f"ROOT=Path('{root}')")
            if name=='full_case.py':
                private=OLD_PRIVATE if mode=='long-baseline' else small
                text=replace(text,"PRIVATE=Path('/root/fdec279-private-v3-20261205')",f"PRIVATE=Path('{private}')")
                text=replace(text,'0::/system.slice/fdec280-case-','0::/system.slice/fdec282-case-')
            if name=='run_preflight.py':
                text=replace(text,'--unit=fdec280-case-v4c-preflight-',f'--unit=fdec282-case-{mode}-preflight-')
            if name=='run_cases.py':
                text=replace(text,"unit='fdec280-case-v4-'+fmt",f"unit='fdec282-case-{mode}-'+fmt")
            if mode!='short-small':
                if name in ('full_case.py','verify_inputs.py'):
                    text=replace(text,'len(rows)!=24','len(rows)!=1')
                    text=replace(text,'list(range(24))','list(range(1))')
                    if name=='full_case.py':
                        old="any(sum(r.get('group')==group_name for r in rows)!=8 for group_name in ('phishing','spam','ordinary'))"
                    else:
                        old="any(sum(r['group']==name for r in rows)!=8 for name in ('phishing','spam','ordinary'))"
                    text=replace(text,old,"rows[0].get('group')!='ordinary'")
                if name=='run_cases.py':
                    text=replace(text,'len(observations)!=24 or valid!=24','len(observations)!=1 or valid!=1')
            write(root/name,text.encode('utf-8'))
    print('Prepared separate protected short and long comparison harnesses.')

if __name__=='__main__': main()
