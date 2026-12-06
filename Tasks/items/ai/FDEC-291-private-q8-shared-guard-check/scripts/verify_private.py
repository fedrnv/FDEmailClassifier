#!/usr/bin/env python3
"""Recheck private provenance, staged copies and test-only source identity."""
import hashlib
import json
import os
import stat
import tarfile
import types
from pathlib import Path

ROOT = Path('/root/fdec291-private-q8-guard-20261206')
SCRIPTS = ROOT/'source/Tasks/items/ai/FDEC-291-private-q8-shared-guard-check/scripts'

def load_pinned(name, filename, expected):
    for path in (Path('/root'), ROOT, ROOT/'source', ROOT/'source/Tasks', ROOT/'source/Tasks/items',
                 ROOT/'source/Tasks/items/ai', SCRIPTS.parent, SCRIPTS):
        info = path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o022 or path.resolve(strict=True) != path:
            raise RuntimeError('invalid private bootstrap directory')
        if path in (Path('/root'), ROOT) and stat.S_IMODE(info.st_mode) != 0o700:
            raise RuntimeError('private bootstrap root is not owner-only')
    path = SCRIPTS/filename
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        info = os.fstat(file.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) & 0o022:
            raise RuntimeError('invalid private bootstrap file')
        data = file.read(65537).replace(b'\r\n', b'\n')
    if len(data) > 65536 or hashlib.sha256(data).hexdigest() != expected:
        raise RuntimeError('private bootstrap identity mismatch')
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), module.__dict__)
    return module

prepare = load_pinned('fdec291_prepare', 'prepare_private.py', 'd432e5d8a19e84d58c0fa7d644f41b53dc58d0d9fdf58f48b95383a71901a177')
overlay_module = load_pinned('fdec291_overlay', 'apply_overlay.py', '27909a42284487ff0b68ecaf0ef096e411debe5eb2d7a81bc7cbc810245a5466')
COMMON_SHA, DESC_SHA, LEGACY_SHA, RUNNER_SHA, load_common = prepare.COMMON_SHA, prepare.DESC_SHA, prepare.LEGACY_SHA, prepare.RUNNER_SHA, prepare.load_common
ARCHIVE_SHA, BASE, EXTRA, PROBE_SHA, secure_open, secure_directory, sha = overlay_module.ARCHIVE_SHA, overlay_module.BASE, overlay_module.EXTRA, overlay_module.PROBE_SHA, overlay_module.secure_open, overlay_module.secure_directory, overlay_module.sha

def verify():
    common = load_common()
    common.private(ROOT, directory=True)
    legacy = common.module('fdec291_verify_legacy', common.LEGACY/'run_case.py', LEGACY_SHA)
    runner = common.module('fdec291_verify_runner', common.ROOT/'run_case.py', RUNNER_SHA)
    selected, _, _, corpus = legacy.inputs()
    q8 = runner.base_variants(selected)['q8']
    paths = [ROOT/'preparation.json', ROOT/'manifest.bin', ROOT/'description.bin', ROOT/'metadata.json',
             ROOT/'invented.json', ROOT/'guard-list.txt', ROOT/'overlay-attestation.json']
    for path in paths: common.private(path)
    prepared = json.loads((ROOT/'preparation.json').read_bytes())
    if prepared.get('schema') != 'fdec291-preparation/v1' or prepared.get('phase') != 'complete' or prepared.get('real_mail') is not False:
        raise RuntimeError('invalid preparation record')
    if (prepared['manifest_sha256'] != legacy.MANIFEST_SHA or prepared['description_sha256'] != DESC_SHA
            or prepared['corpus_sha256'] != corpus or common.sha(ROOT/'manifest.bin') != legacy.MANIFEST_SHA
            or common.sha(ROOT/'description.bin') != DESC_SHA):
        raise RuntimeError('metadata identity mismatch')
    if prepared['q8'] != {'source':str(q8[0]),'sha256':q8[1],'size':q8[2]}:
        raise RuntimeError('derivative identity mismatch')
    if json.loads((ROOT/'metadata.json').read_bytes()) != {'q8_sha256':q8[1],'q8_size':q8[2]}:
        raise RuntimeError('private metadata mismatch')
    expected_lines = ['fdec-private-shared-guard/v1', f"general-833 {q8[1]} {selected['adapter833'][1]}",
                      f"general-1234 {q8[1]} {selected['adapter1234'][1]}", f'security {q8[1]} -']
    if (ROOT/'guard-list.txt').read_bytes() != ('\n'.join(expected_lines)+'\n').encode('ascii'):
        raise RuntimeError('private guard tuple mismatch')
    if common.sha(ROOT/'guard-list.txt') != prepared['guard_list_sha256'] or common.sha(ROOT/'invented.json') != prepared['invented_sha256']:
        raise RuntimeError('private fixture changed')
    invented = json.loads((ROOT/'invented.json').read_bytes())
    if (set(invented) != {'source','body','subject','system'} or invented['source'] != 'newly-invented'
            or not any(ord(c) > 127 for c in invented['body'])):
        raise RuntimeError('invalid invented fixture')
    doc = json.loads((ROOT/'manifest.bin').read_bytes())
    mapping = {
        'base/base-f16.gguf':'base', 'providers/833_step650/classifier-f16.gguf':'merged833',
        'providers/1234_step960/classifier-f16.gguf':'merged1234',
        'providers/833_step650/adapter-f16.gguf':'adapter833',
        'providers/1234_step960/adapter-f16.gguf':'adapter1234', 'runtime-contract.json':'contract',
        'security/spam/model.safetensors':None, 'security/phishing/model.safetensors':None,
        'security/spam/calibration.json':None, 'security/phishing/calibration.json':None,
    }
    if set(prepared['components']) != set(mapping): raise RuntimeError('component inventory mismatch')
    expected_cache = set()
    for logical, role in mapping.items():
        matches = [row for row in doc['files'] if row['path'] == logical]
        if len(matches) != 1: raise RuntimeError('ambiguous component')
        row = matches[0]; digest = row['sha256']; size = row['size']
        source = selected[role][0] if role else legacy.ORIGINAL/'cache'/(digest + Path(logical).suffix)
        if prepared['components'][logical] != {'sha256':digest,'size':size,'source':str(source)}:
            raise RuntimeError('component provenance mismatch')
        target = ROOT/'cache'/(digest+Path(logical).suffix)
        for path in (source,target):
            info = common.private(path)
            if info.st_size != size or common.sha(path) != digest: raise RuntimeError('component changed')
        expected_cache.add(target.name)
    target = ROOT/'cache'/(q8[1]+'.gguf')
    info = common.private(target)
    if info.st_size != q8[2] or common.sha(target) != q8[1]: raise RuntimeError('Q8 copy changed')
    expected_cache.add(target.name)
    common.private(ROOT/'cache', directory=True)
    if {entry.name for entry in (ROOT/'cache').iterdir()} != expected_cache:
        raise RuntimeError('unexpected staged cache entry')

    overlay = json.loads((ROOT/'overlay-attestation.json').read_bytes())
    if overlay.get('schema') != 'fdec291-test-overlay/v1' or overlay.get('test_only') is not True or overlay.get('archive_sha256') != ARCHIVE_SHA or overlay.get('probe_sha256') != PROBE_SHA or overlay.get('baseline') != BASE:
        raise RuntimeError('overlay proof mismatch')
    source = ROOT/'source'
    probe = source/'Tasks/items/ai/FDEC-291-private-q8-shared-guard-check/scripts/bridge_probe.rs'
    if sha(probe.read_bytes()) != PROBE_SHA: raise RuntimeError('test probe changed')
    archive = ROOT/'source.tar'
    fd = secure_open(archive, os.O_RDONLY)
    seen = set()
    known = set()
    with os.fdopen(fd, 'rb') as raw:
        if hashlib.file_digest(raw, 'sha256').hexdigest() != ARCHIVE_SHA: raise RuntimeError('source archive changed')
        raw.seek(0)
        with tarfile.open(fileobj=raw, mode='r:') as tar:
            for entry in tar:
                name = entry.name
                rel = Path(name)
                if rel.is_absolute() or '..' in rel.parts or not (entry.isfile() or entry.isdir()):
                    raise RuntimeError('invalid source archive entry')
                known.add(rel.as_posix().rstrip('/'))
                if entry.isdir():
                    secure_directory(source/rel)
                    continue
                path = source/name
                file_fd = secure_open(path, os.O_RDONLY)
                with os.fdopen(file_fd, 'rb') as current, tar.extractfile(entry) as original:
                    data = current.read(); before = original.read()
                expected = before + b'\n' + EXTRA[name].encode('utf-8') if name in EXTRA else before
                if data != expected: raise RuntimeError('tested source mismatch')
                if name in EXTRA:
                    seen.add(name)
                    if sha(data) != overlay['overlay'].get(name): raise RuntimeError('overlay content mismatch')
    if seen != set(EXTRA): raise RuntimeError('overlay inventory mismatch')
    extra_root = 'Tasks/items/ai/FDEC-291-private-q8-shared-guard-check/scripts'
    allowed = {extra_root, *(extra_root + '/' + name for name in (
        'apply_overlay.py','prepare_private.py','bridge_probe.rs','verify_private.py',
        'build_private.py','run_case.py','test_overlay.py','independent_recount.py'))}
    for path in source.rglob('*'):
        relative = path.relative_to(source).as_posix()
        if relative not in known and relative not in allowed: raise RuntimeError('unexpected source entry')
        if path.is_dir(): secure_directory(path)
        elif relative in allowed: os.close(secure_open(path, os.O_RDONLY))
    # Cargo searches current and ancestor .cargo directories as well as CARGO_HOME.
    for directory in (source, ROOT, Path('/root'), Path('/'), Path('/root/fdec-linux-build-20261204/cargo')):
        cargo = directory if directory.name == 'cargo' else directory/'.cargo'
        for name in ('config','config.toml'):
            if os.path.lexists(cargo/name): raise RuntimeError('unexpected Cargo configuration')
    return {'preparation_sha256':common.sha(ROOT/'preparation.json'),
            'manifest_sha256':legacy.MANIFEST_SHA,'description_sha256':DESC_SHA,
            'guard_list_sha256':prepared['guard_list_sha256'],
            'invented_sha256':prepared['invented_sha256'],
            'overlay_sha256':common.sha(ROOT/'overlay-attestation.json')}

if __name__ == '__main__':
    verify()
    print('Private provenance, copies and test source verified.')
