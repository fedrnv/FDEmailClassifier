#!/usr/bin/env python3
"""Prepare and recheck the owner-private test-only source and corpus."""
import hashlib
import json
import os
import stat
import sys
import tarfile
import types
from pathlib import Path

ROOT = Path('/root/fdec294-q8-worker-20261206')
OLD = Path('/root/fdec291-private-q8-guard-20261206')
OLD_VERIFY = OLD/'source/Tasks/items/ai/FDEC-291-private-q8-shared-guard-check/scripts/verify_private.py'
OLD_VERIFY_SHA = '40d4556a3097b37ee1a393211c98464934722e2aed1490b1eca29c598de2a7e1'
ARCHIVE_SHA = 'b1344c8d2257aada5a9cda7f341240522901185f0307be6e59e93e7b470679a9'
PROBE_SHA = 'e212be6e27a3a3f9e039fc73905fb107739b50f1657ab47b86e6ce53f795ab7c'
BASE_SHA = 'c5f94426e0ce52d8495d7e62e9958def1eb24eaefa0ec13b9803d4f5c2623034'
SOURCE_FILE = 'crates/core/src/models/selected/tests/shared_binding_tests/quantized_native_tests.rs'
PROBE_FILE = 'Tasks/items/ai/FDEC-294-private-q8-worker-profile-comparison/scripts/worker_probe.rs'
OVERLAY = b'\ninclude!(concat!(env!("CARGO_MANIFEST_DIR"), "/../../Tasks/items/ai/FDEC-294-private-q8-worker-profile-comparison/scripts/worker_probe.rs"));\n'

def sha(path):
    with path.open('rb') as file: return hashlib.file_digest(file, 'sha256').hexdigest()

def private(path, directory=False):
    info = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    if not kind(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077 or path.resolve(strict=True) != path:
        raise RuntimeError('invalid private object')
    if not directory and info.st_nlink != 1: raise RuntimeError('linked private object')
    return info

def load_old():
    fd = os.open(OLD_VERIFY, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        info = os.fstat(file.fileno())
        data = file.read(65537).replace(b'\r\n', b'\n')
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) & 0o022:
        raise RuntimeError('invalid prior verifier')
    if len(data) > 65536 or hashlib.sha256(data).hexdigest() != OLD_VERIFY_SHA:
        raise RuntimeError('prior verifier changed')
    module = types.ModuleType('fdec294_prior'); module.__file__ = str(OLD_VERIFY)
    exec(compile(data, str(OLD_VERIFY), 'exec'), module.__dict__)
    return module

def save(path, data):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as file:
        file.write(data); file.flush(); os.fsync(file.fileno())

def verify_source(overlaid):
    archive = ROOT/'source.tar'; private(archive)
    if sha(archive) != ARCHIVE_SHA: raise RuntimeError('archive mismatch')
    source = ROOT/'source'; private(source, True)
    known = set()
    with tarfile.open(archive, 'r:') as tar:
        for item in tar:
            rel = Path(item.name)
            if rel.is_absolute() or '..' in rel.parts or not (item.isfile() or item.isdir()):
                raise RuntimeError('invalid archive member')
            name = rel.as_posix().rstrip('/')
            if name in known: raise RuntimeError('duplicate archive member')
            known.add(name)
            target = source/rel
            if item.isdir():
                private(target, True)
            else:
                private(target)
                data = target.read_bytes()
                expected = tar.extractfile(item).read()
                if overlaid and name == SOURCE_FILE: expected += OVERLAY
                if data != expected: raise RuntimeError('source content changed')
    extra_dir = str(Path(PROBE_FILE).parent)
    allowed = {extra_dir, PROBE_FILE} if overlaid else set()
    for path in source.rglob('*'):
        relative = path.relative_to(source).as_posix()
        if relative not in known and relative not in allowed: raise RuntimeError('unexpected source entry')
        private(path, path.is_dir())
    if overlaid:
        if sha(source/PROBE_FILE) != PROBE_SHA: raise RuntimeError('probe changed')
    for directory in (source, ROOT, Path('/root'), Path('/'), Path('/root/fdec-linux-build-20261204/cargo')):
        cargo = directory if directory.name == 'cargo' else directory/'.cargo'
        if any(os.path.lexists(cargo/name) for name in ('config','config.toml')):
            raise RuntimeError('unexpected Cargo configuration')

def verify():
    private(ROOT, True)
    previous = load_old(); prior = previous.verify()
    common = previous.load_common()
    legacy = common.module('fdec294_legacy', common.LEGACY/'run_case.py', previous.LEGACY_SHA)
    _, rows, _, corpus_sha = legacy.inputs()
    if len(rows) != 24: raise RuntimeError('unexpected corpus size')
    corpus = ROOT/'corpus.json'; private(corpus)
    if sha(corpus) != corpus_sha: raise RuntimeError('corpus copy mismatch')
    document = json.loads(corpus.read_bytes())
    if document.get('source') != 'newly_invented' or document.get('schema') != 'fdec-artificial-safety-smoke/v1':
        raise RuntimeError('unexpected corpus provenance')
    if [row.get('index') for row in document.get('rows', [])] != list(range(24)):
        raise RuntimeError('unexpected corpus indexes')
    verify_source(True)
    return {'prior': prior, 'corpus_sha256': corpus_sha, 'source_archive_sha256': ARCHIVE_SHA,
            'probe_sha256': PROBE_SHA, 'guard_sha256': sha(OLD/'guard-list.txt')}

def main():
    if os.geteuid() != 0: raise RuntimeError('root required')
    private(ROOT, True)
    if sys.argv[1:] not in ([], ['--resume-extracted']): raise RuntimeError('invalid preparation mode')
    resume = bool(sys.argv[1:])
    if os.path.lexists(ROOT/'preparation.json'):
        raise RuntimeError('preparation already complete')
    if not resume and (os.path.lexists(ROOT/'source') or os.path.lexists(ROOT/'corpus.json')):
        raise RuntimeError('partial preparation requires explicit reconciliation')
    previous = load_old(); previous.verify()
    common = previous.load_common()
    legacy = common.module('fdec294_prepare_legacy', common.LEGACY/'run_case.py', previous.LEGACY_SHA)
    _, _, _, corpus_sha = legacy.inputs()
    corpus = legacy.OLD/'corpus.json'; common.private(corpus)
    data = corpus.read_bytes()
    if hashlib.sha256(data).hexdigest() != corpus_sha: raise RuntimeError('corpus changed')
    if resume:
        private(ROOT/'corpus.json')
        if (ROOT/'corpus.json').read_bytes() != data: raise RuntimeError('partial corpus mismatch')
    else:
        save(ROOT/'corpus.json', data)
    archive = ROOT/'source.tar'; private(archive)
    if sha(archive) != ARCHIVE_SHA: raise RuntimeError('archive mismatch')
    source = ROOT/'source'
    if not resume:
        source.mkdir(mode=0o700)
        with tarfile.open(archive, 'r:') as tar:
            members = tar.getmembers()
            if any(Path(item.name).is_absolute() or '..' in Path(item.name).parts or not (item.isdir() or item.isfile()) for item in members):
                raise RuntimeError('invalid archive')
            tar.extractall(source, members=members, filter='data')
        for path in [source, *source.rglob('*')]:
            info = path.lstat()
            if not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)) or info.st_uid != 0:
                raise RuntimeError('invalid extracted object')
            os.chmod(path, (stat.S_IMODE(info.st_mode) & ~0o077))
    verify_source(False)
    original = source/SOURCE_FILE
    if hashlib.sha256(original.read_bytes().replace(b'\r\n', b'\n')).hexdigest() != BASE_SHA:
        raise RuntimeError('overlay baseline mismatch')
    probe = ROOT/'worker_probe.rs'; private(probe)
    if sha(probe) != PROBE_SHA: raise RuntimeError('probe mismatch')
    target = source/PROBE_FILE; target.parent.mkdir(mode=0o700)
    save(target, probe.read_bytes())
    fd = os.open(original, os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'ab') as file:
        file.write(OVERLAY); file.flush(); os.fsync(file.fileno())
    record = verify()
    save(ROOT/'preparation.json', json.dumps({'schema':'fdec294-preparation/v1','test_only':True,
         'source_revision':'94d0506','verified':record}, sort_keys=True).encode('ascii'))
    print('Private source, selected inputs and invented corpus verified.')

if __name__ == '__main__': main()
