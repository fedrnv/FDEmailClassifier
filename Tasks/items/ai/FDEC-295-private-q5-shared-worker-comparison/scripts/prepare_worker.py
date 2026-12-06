#!/usr/bin/env python3
"""Prepare an isolated test-only Q5 worker source and private cache."""
import hashlib
import json
import os
import stat
import sys
import tarfile
import types
from pathlib import Path

ROOT=Path('/root/fdec295-q5-worker-20261206')
OLD=Path('/root/fdec291-private-q8-guard-20261206')
ARCHIVE_SHA='7104ae92e9393a7c07b4ec598bc84c6a510efaca00974124d644c8f3be1a4d5c'
GATE_SHA='df6ed0b6af3abf3400de5610ec1f6a36118d8f944cacfaf10172aa8ecb1ea344'
PROBE_SHA='c0b9ed392d0fb0dce3e6142b97bef01c3050c05c32492d5bed281608c423ada2'
SEALED='crates/core/src/models/selected/manifest/shared/quantized/sealed.rs'
TESTS='crates/core/src/models/selected/tests/shared_binding_tests/quantized_native_tests.rs'
PROBE='Tasks/items/ai/FDEC-295-private-q5-shared-worker-comparison/scripts/worker_probe_q5.rs'

def sha(path):
    with path.open('rb') as file: return hashlib.file_digest(file,'sha256').hexdigest()

def private(path,directory=False):
    info=path.lstat(); kind=stat.S_ISDIR if directory else stat.S_ISREG
    if (not kind(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077
            or path.resolve(strict=True)!=path or (not directory and info.st_nlink!=1)):
        raise RuntimeError('invalid private worker object')
    return info

def load_selected_gate():
    private(ROOT,True); path=ROOT/'selected_gate.py'
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as file:
        info=os.fstat(file.fileno()); data=file.read(65537)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_nlink!=1 or stat.S_IMODE(info.st_mode)&0o077
            or len(data)>65536 or hashlib.sha256(data).hexdigest()!=GATE_SHA):
        raise RuntimeError('selected gate changed')
    module=types.ModuleType('fdec295_selected_gate'); module.__file__=str(path)
    exec(compile(data,str(path),'exec'),module.__dict__)
    return module

def overlay(name,data):
    if name==SEALED:
        eol=b'\r\n' if b'\r\n' in data else b'\n'
        a=b'    Q4KM,'+eol
        b=b'            "Q4_K_M" => QuantizedFormat::Q4KM,'+eol
        if data.count(a)!=1 or data.count(b)!=1: raise RuntimeError('unexpected format source')
        data=data.replace(a,a+b'    #[cfg(test)]'+eol+b'    Q5KM,'+eol)
        data=data.replace(b,b+b'            #[cfg(test)]'+eol+b'            "Q5_K_M" => QuantizedFormat::Q5KM,'+eol)
    if name==TESTS:
        data+=b'\ninclude!(concat!(env!("CARGO_MANIFEST_DIR"), "/../../Tasks/items/ai/FDEC-295-private-q5-shared-worker-comparison/scripts/worker_probe_q5.rs"));\n'
    return data

def save(path,data):
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as file: file.write(data); file.flush(); os.fsync(file.fileno())

def copy_checked(source,target):
    fd=os.open(source,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    out=os.open(target,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    digest=hashlib.sha256(); size=0
    with os.fdopen(fd,'rb') as incoming,os.fdopen(out,'wb') as outgoing:
        info=os.fstat(incoming.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077:
            raise RuntimeError('invalid source copy')
        while True:
            block=incoming.read(1024*1024)
            if not block: break
            digest.update(block); size+=len(block); outgoing.write(block)
        outgoing.flush(); os.fsync(outgoing.fileno())
    if sha(source)!=digest.hexdigest() or sha(target)!=digest.hexdigest() or target.stat().st_size!=size:
        raise RuntimeError('copy identity mismatch')

def verify_source():
    archive=ROOT/'source.tar'; private(archive)
    if sha(archive)!=ARCHIVE_SHA: raise RuntimeError('source archive changed')
    source=ROOT/'source'; private(source,True); known=set()
    with tarfile.open(archive,'r:') as tar:
        for item in tar:
            rel=Path(item.name); name=rel.as_posix().rstrip('/')
            if rel.is_absolute() or '..' in rel.parts or not (item.isfile() or item.isdir()) or name in known:
                raise RuntimeError('invalid source archive entry')
            known.add(name); target=source/rel
            if item.isdir(): private(target,True)
            else:
                private(target); original=tar.extractfile(item)
                if original is None or target.read_bytes()!=overlay(name,original.read()): raise RuntimeError('source overlay mismatch')
    allowed={str(Path(PROBE).parent).replace('\\','/'),PROBE}
    for path in source.rglob('*'):
        relative=path.relative_to(source).as_posix()
        if relative not in known and relative not in allowed: raise RuntimeError('unexpected source entry')
        private(path,path.is_dir())
    if sha(source/PROBE)!=PROBE_SHA: raise RuntimeError('worker probe changed')
    for directory in (source,ROOT,Path('/root'),Path('/'),Path('/root/fdec-linux-build-20261204/cargo')):
        cargo=directory if directory.name=='cargo' else directory/'.cargo'
        if any(os.path.lexists(cargo/name) for name in ('config','config.toml')):
            raise RuntimeError('unexpected Cargo configuration')

def expected_guard(manifest,selected):
    rows={}
    for logical in ('providers/833_step650/adapter-f16.gguf','providers/1234_step960/adapter-f16.gguf'):
        matches=[row for row in manifest['files'] if row['path']==logical]
        if len(matches)!=1: raise RuntimeError('ambiguous adapter identity')
        rows[logical]=matches[0]['sha256']
    digest=selected['candidate_sha256']
    return ('fdec-private-shared-guard/v1\n'
            +f"general-833 {digest} {rows['providers/833_step650/adapter-f16.gguf']}\n"
            +f"general-1234 {digest} {rows['providers/1234_step960/adapter-f16.gguf']}\n"
            +f'security {digest} -\n').encode('ascii')

def verify():
    gate=load_selected_gate(); selected=gate.verify(); converter=gate.load_gate().converter_module(); prior=converter.load_previous()
    verify_source(); staged=ROOT/'selected'; cache=staged/'cache'
    private(staged,True); private(cache,True)
    original_cache=OLD/'cache'; prior.private(OLD,True); prior.private(original_cache,True)
    source_names={p.name for p in original_cache.iterdir()}
    expected_names=source_names|{selected['candidate_sha256']+'.gguf'}
    if len(expected_names)!=len(source_names)+1 or {p.name for p in cache.iterdir()}!=expected_names:
        raise RuntimeError('staged cache inventory mismatch')
    for name in source_names:
        source=original_cache/name; target=cache/name
        private(source); private(target)
        if source.stat().st_size!=target.stat().st_size or sha(source)!=sha(target): raise RuntimeError('staged input changed')
    candidate=cache/(selected['candidate_sha256']+'.gguf'); private(candidate)
    if candidate.stat().st_size!=selected['candidate_bytes'] or sha(candidate)!=selected['candidate_sha256']:
        raise RuntimeError('staged Q5 changed')
    for name in ('manifest.bin','description.bin'):
        source=OLD/name; target=staged/name; private(source); private(target)
        if sha(source)!=sha(target): raise RuntimeError('staged metadata changed')
    metadata=staged/'metadata.json'; guard=ROOT/'guard-list.txt'; corpus=ROOT/'corpus.json'
    for path in (metadata,guard,corpus): private(path)
    if json.loads(metadata.read_bytes())!={'q5_sha256':selected['candidate_sha256'],'q5_size':selected['candidate_bytes']}:
        raise RuntimeError('staged Q5 metadata mismatch')
    if guard.read_bytes()!=expected_guard(json.loads((staged/'manifest.bin').read_bytes()),selected):
        raise RuntimeError('Q5 guard list mismatch')
    if sha(corpus)!=selected['corpus_sha256']: raise RuntimeError('invented corpus changed')
    if gate.verify()!=selected: raise RuntimeError('selected inputs changed')
    return {'selected':selected,'source_archive_sha256':ARCHIVE_SHA,'probe_sha256':PROBE_SHA,
            'guard_sha256':sha(guard),'corpus_sha256':sha(corpus)}

def main():
    os.umask(0o077)
    if os.geteuid()!=0 or sys.version_info[:2]!=(3,13) or sys.argv[1:]: raise RuntimeError('invalid worker preparation')
    gate=load_selected_gate(); converter=gate.load_gate().converter_module(); prior=converter.load_previous()
    common=prior.load_old().load_common(); common.isolation('fdec295-prepare-worker'); selected=gate.verify()
    for name in ('source','selected','corpus.json','guard-list.txt','worker-preparation.json'):
        if os.path.lexists(ROOT/name): raise RuntimeError('partial worker preparation requires reconciliation')
    probe=ROOT/'worker_probe_q5.rs'; private(probe)
    if sha(probe)!=PROBE_SHA: raise RuntimeError('worker probe changed')
    archive=ROOT/'source.tar'; private(archive)
    if sha(archive)!=ARCHIVE_SHA: raise RuntimeError('source archive changed')
    source=ROOT/'source'; source.mkdir(mode=0o700)
    with tarfile.open(archive,'r:') as tar:
        members=tar.getmembers(); seen=set()
        for item in members:
            rel=Path(item.name); name=rel.as_posix().rstrip('/')
            if rel.is_absolute() or '..' in rel.parts or not (item.isfile() or item.isdir()) or name in seen:
                raise RuntimeError('invalid source archive')
            seen.add(name)
        tar.extractall(source,members=members,filter='data')
    for path in [source,*source.rglob('*')]:
        info=path.lstat()
        if not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)) or info.st_uid!=0:
            raise RuntimeError('invalid extracted object')
        os.chmod(path,stat.S_IMODE(info.st_mode)&~0o077)
    for name in (SEALED,TESTS):
        path=source/name; private(path); original=path.read_bytes()
        fd=os.open(path,os.O_WRONLY|os.O_TRUNC|os.O_NOFOLLOW|os.O_CLOEXEC)
        with os.fdopen(fd,'wb') as file: file.write(overlay(name,original)); file.flush(); os.fsync(file.fileno())
    target=source/PROBE; target.parent.mkdir(mode=0o700); save(target,probe.read_bytes())
    verify_source()
    staged=ROOT/'selected'; staged.mkdir(mode=0o700); cache=staged/'cache'; cache.mkdir(mode=0o700)
    old_cache=OLD/'cache'; prior.private(OLD,True); prior.private(old_cache,True)
    for source_file in old_cache.iterdir():
        prior.private(source_file); copy_checked(source_file,cache/source_file.name)
    candidate=ROOT/'selected-v1-q5.gguf'; prior.private(candidate)
    copy_checked(candidate,cache/(selected['candidate_sha256']+'.gguf'))
    for name in ('manifest.bin','description.bin'):
        prior.private(OLD/name); copy_checked(OLD/name,staged/name)
    save(staged/'metadata.json',json.dumps({'q5_sha256':selected['candidate_sha256'],'q5_size':selected['candidate_bytes']},sort_keys=True).encode('ascii'))
    save(ROOT/'guard-list.txt',expected_guard(json.loads((staged/'manifest.bin').read_bytes()),selected))
    old_corpus=Path('/root/fdec294-q8-worker-20261206/corpus.json'); prior.private(old_corpus)
    copy_checked(old_corpus,ROOT/'corpus.json')
    result=verify()
    if result['selected']!=selected: raise RuntimeError('selected input changed')
    save(ROOT/'worker-preparation.json',json.dumps({'schema':'fdec295-worker-preparation/v1','phase':'complete',
         'source_revision':'042853b','test_only':True,'verified':result},sort_keys=True).encode('ascii'))
    print('Private Q5 worker source and selected cache prepared.')

if __name__=='__main__': main()
