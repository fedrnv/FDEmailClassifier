#!/usr/bin/env python3
"""Bind the private comparison builds to source and explicit build options."""
import hashlib
import json
import os
import stat
import subprocess
import sys
import tarfile
from pathlib import Path
BASE=Path('/root/fdec282-microbatch-20261205')
OLD=Path('/root/fdec279-private-v3-20261205')
ARCHIVE_SHA='46d7adbb48da8e3369cbe40416c2dc6e87bde3b5751d37d6cf2c8728474338c2'
OVERRIDES={
 'crates/core/Cargo.toml':'a1b5a47fea28361169b1191c65b2553f7f2320490f608c89b5c115f74ca35d63',
 'crates/core/build.rs':'8a9859e3225bfb443a7da075c11ed3145245523d63e9dce100ba135c96b35ce9',
 'crates/core/src/inference/README.md':'42341d5239976fdef3ec8193c8515a081646818eae421ff74cb913dd94cef32d',
 'crates/core/src/inference/tests.rs':'7886899562c306e6cbcf0258c0aa04b9cc3de1498d1832abacd132d378294160',
 'crates/core/src/inference/native/CMakeLists.txt':'33796c54ab4b4cdacfdd370b1e66f76d23c30a4b0596df3a7cbdbbdd5deebd75',
 'crates/core/src/inference/native/shim.cpp':'9f7cf05073d412c1f90dbf66103d508cbdfa7b5fa49a24e087aaa6852922b374',
 'crates/core/src/inference/fixtures/microbatch-technical-reference.json':'29361bc0848a15452f6f253b141b24e335821716c8ae825a0561ec759cafcec8',
 'bindings/python/Cargo.toml':'07df307e118d8e6bbd0bf10cd5a376f3e965be9bfaa489d1d20ea58cb99257c6',
 'bindings/python/README.md':'cda270e7657efd524cc99600bc30e80729d1eed967b986a8b79e99b9bcd627b6',
}
def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def norm(data): return hashlib.sha256(data.replace(b'\r\n',b'\n')).hexdigest()
def directory(path):
    m=path.lstat()
    if not stat.S_ISDIR(m.st_mode) or m.st_uid!=0 or stat.S_IMODE(m.st_mode)!=0o700 or path.resolve(strict=True)!=path: raise RuntimeError('invalid private directory')
def private(path):
    m=path.lstat()
    if not stat.S_ISREG(m.st_mode) or m.st_uid!=0 or stat.S_IMODE(m.st_mode)&0o077: raise RuntimeError('invalid private file')
def save(path,data):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f: f.write((json.dumps(data,sort_keys=True)+'\n').encode('ascii'))
def main():
    os.umask(0o077)
    if os.geteuid()!=0 or sys.argv[1:] not in (['--before'],['--after']): raise RuntimeError('invalid invocation')
    for path in (Path('/root'),BASE,OLD,OLD/'pkg-private',OLD/'pkg-private/fdemailclassifier',BASE/'target-private'): directory(path)
    archive=BASE/'base.tar'; private(archive)
    if sha(archive)!=ARCHIVE_SHA: raise RuntimeError('source archive mismatch')
    source=BASE/'source'; seen=set(); inventory=set()
    with tarfile.open(archive,'r:') as tar:
        for item in tar:
            if item.issym() or item.islnk(): raise RuntimeError('unsupported archive link')
            if not item.isfile(): continue
            path=Path(item.name)
            if path.is_absolute() or '..' in path.parts: raise RuntimeError('invalid archive path')
            name=path.as_posix(); inventory.add(name); candidate=source/path
            if name in OVERRIDES:
                if norm(candidate.read_bytes())!=OVERRIDES[name]: raise RuntimeError('modified source mismatch')
                seen.add(name)
            else:
                raw=tar.extractfile(item)
                if raw is None or hashlib.sha256(raw.read()).hexdigest()!=sha(candidate): raise RuntimeError('archive source mismatch')
    for name in set(OVERRIDES)-seen:
        if norm((source/name).read_bytes())!=OVERRIDES[name]: raise RuntimeError('new source mismatch')
    inventory.update(set(OVERRIDES)-seen)
    actual=set()
    for parent,dirs,files in os.walk(source,followlinks=False):
        for name in dirs+files:
            path=Path(parent)/name
            if path.is_symlink(): raise RuntimeError('unexpected source link')
        for name in files: actual.add((Path(parent)/name).relative_to(source).as_posix())
    if actual!=inventory: raise RuntimeError('unexpected source inventory')
    for root in (BASE,Path('/root'),Path('/'),Path('/root/fdec-linux-build-20261204/cargo')):
        for name in ('.cargo/config','.cargo/config.toml') if root!=Path('/root/fdec-linux-build-20261204/cargo') else ('config','config.toml'):
            if os.path.lexists(root/name): raise RuntimeError('unexpected Cargo configuration')
    tree=Path('/root/fdec272-release-20261205/source/Tasks/items/ai/FDEC-267-private-quantized-model-comparison/evidence/verify_llama_source.py')
    if norm(tree.read_bytes())!='ba4b7e4d850b2661cfe15ed27178ee8b59bf0d2d6d52fd6a7c611ed2ea9658a3': raise RuntimeError('upstream verifier mismatch')
    verifier=OLD/'verify_builds.py'; identities=OLD/'source-identities.json'
    if sha(verifier)!='bf4920be487594ef4965be9d95bfacd0e92379b8e03c158643b61d48cc16e4cb' or sha(identities)!='a7d539e258195cb6dbe9274246c52c27086cc76a1ee59c74c308302b5a9681b2': raise RuntimeError('baseline verifier mismatch')
    for script in (tree,verifier):
        subprocess.run(['/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8','/usr/bin/python3','-I','-B',str(script)],stdin=subprocess.DEVNULL,check=True)
    matches=list((BASE/'target-private/release/build').glob('fdemailclassifier-core-*/out/fdec-native-build'))
    if len(matches)!=1: raise RuntimeError('ambiguous native build')
    build=matches[0]; cache=(build/'CMakeCache.txt').read_text(encoding='utf-8')
    for line in ('FDEC_AVX2:BOOL=ON','FDEC_SMALL_CPU_UBATCH:BOOL=ON','FDEC_VULKAN:UNINITIALIZED=OFF','GGML_CUDA:BOOL=OFF'):
        if line not in cache.splitlines(): raise RuntimeError('unexpected build configuration')
    flags=(build/'CMakeFiles/fdec_native.dir/flags.make').read_text(encoding='utf-8')
    if '-DFDEC_SMALL_CPU_UBATCH=1' not in flags: raise RuntimeError('missing compiled definition')
    small=BASE/'target-private/release/lib_native.so'; baseline=OLD/'pkg-private/fdemailclassifier/_native.so'; guard=OLD/'private-guard.txt'
    for path in (small,baseline,guard,OLD/'private.sha256'): private(path)
    if sha(baseline)!=(OLD/'private.sha256').read_text(encoding='ascii').strip(): raise RuntimeError('baseline artifact mismatch')
    identities=guard.read_text(encoding='ascii').splitlines()
    if len(identities)!=7 or identities[0]!='fdec-private-guard/v1': raise RuntimeError('guard identity mismatch')
    small_bytes=small.read_bytes(); baseline_bytes=baseline.read_bytes()
    if any(line.split(' ')[1].encode('ascii') not in small_bytes or line.split(' ')[1].encode('ascii') not in baseline_bytes for line in identities[1:]): raise RuntimeError('guard identities absent')
    result={'stage':sys.argv[1][2:],'phase':'complete','small_sha256':sha(small),'baseline_sha256':sha(baseline),'guard_sha256':sha(guard),
            'archive_sha256':ARCHIVE_SHA,'source_sha256':OVERRIDES,'avx2':True,'small_cpu_ubatch':True,'cuda':False,'vulkan':False}
    if result['small_sha256']==result['baseline_sha256']: raise RuntimeError('variant artifact not distinct')
    if result['stage']=='after':
        before=BASE/'build-before.json'; private(before); prior=json.loads(before.read_bytes())
        if {k:v for k,v in prior.items() if k!='stage'}!={k:v for k,v in result.items() if k!='stage'}: raise RuntimeError('build changed')
    save(BASE/('build-'+result['stage']+'.json'),result)
    print('Verified private build source, pinned upstream, options and artifact bindings.')
if __name__=='__main__': main()
