#!/usr/bin/env python3
"""Bind the diagnostic binary, inputs and linked native libraries privately."""
import hashlib
import json
import os
import stat
import sys
from pathlib import Path
BASE=Path('/root/fdec282-microbatch-20261205')
NATIVE=BASE/'target-private/release/build/fdemailclassifier-core-3371d6d6c06af45a/out/fdec-native-build'
LIBS=('llama-source/src/libllama.a','llama-source/ggml/src/libggml.a',
      'llama-source/ggml/src/libggml-cpu.a','llama-source/ggml/src/libggml-base.a')
SOURCE_SHA='2554b16a9c22ca57ec125044af99abdac8de5195a2ed08def8f778963161547e'
SHIM_SHA='9f7cf05073d412c1f90dbf66103d508cbdfa7b5fa49a24e087aaa6852922b374'
def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def norm(path): return hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
def private(path):
    m=path.lstat()
    if not stat.S_ISREG(m.st_mode) or m.st_uid!=0 or stat.S_IMODE(m.st_mode)&0o077: raise RuntimeError('invalid private input')
def main():
    os.umask(0o077)
    if os.geteuid()!=0 or sys.argv[1:] not in (['--before'],['--after']): raise RuntimeError('invalid invocation')
    for path in (Path('/root'),BASE):
        info=path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700 or path.resolve(strict=True)!=path:
            raise RuntimeError('invalid private directory')
    source=BASE/'token_counter.cpp'; shim=BASE/'source/crates/core/src/inference/native/shim.cpp'
    if norm(source)!=SOURCE_SHA or norm(shim)!=SHIM_SHA: raise RuntimeError('diagnostic source mismatch')
    build=BASE/'build-before.json'; private(build); verified=json.loads(build.read_bytes())
    if verified.get('stage')!='before' or verified.get('phase')!='complete' or verified.get('small_cpu_ubatch') is not True: raise RuntimeError('native build unavailable')
    exe=BASE/'token-counter-v3'; sidecar=BASE/'token-counter-v3.sha256'
    for path in (exe,sidecar): private(path)
    if sha(exe)!=sidecar.read_text(encoding='ascii').strip(): raise RuntimeError('diagnostic binary changed')
    result={'stage':sys.argv[1][2:],'phase':'complete','executable_sha256':sha(exe),'source_sha256':SOURCE_SHA,
            'shim_sha256':SHIM_SHA,'small_artifact_sha256':verified['small_sha256'],
            'libraries_sha256':{name:sha(NATIVE/name) for name in LIBS}}
    if result['stage']=='after':
        before=BASE/'token-build-before.json'; private(before); old=json.loads(before.read_bytes())
        if {k:v for k,v in old.items() if k!='stage'}!={k:v for k,v in result.items() if k!='stage'}: raise RuntimeError('diagnostic build changed')
    path=BASE/('token-build-'+result['stage']+'.json')
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f: f.write((json.dumps(result,sort_keys=True)+'\n').encode('ascii'))
    print('Bound the private token diagnostic to its source and linked libraries.')
if __name__=='__main__': main()
