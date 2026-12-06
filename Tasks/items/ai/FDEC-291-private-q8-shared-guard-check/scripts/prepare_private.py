#!/usr/bin/env python3
"""Verify protected provenance and copy exact inputs into an isolated cache."""
import hashlib
import json
import os
import secrets
import shutil
import stat
import sys
from pathlib import Path

ROOT = Path('/root/fdec291-private-q8-guard-20261206')
COMMON = Path('/root/fdec287-shared-quantized-20261206/common.py')
COMMON_SHA = 'd485aa7c0f71526fbd2785023c903205af73f4dabab1c0c0a52c5b65d458de34'
RUNNER_SHA = '79713841af5872ac4d87ed2ede2a1229e1811a08efb09ff1cdfe8a906c257040'
LEGACY_SHA = '683d3cc8437e7f23d1426e1081c44fc0d2bc562084c5ddbd5a1df64d2dbfe780'
DESC_SHA = '5406ce2eac1606d55371e0429e8fc820062c2887deb7c0456d7c1de5448c1249'

def load_common():
    import types
    fd = os.open(COMMON, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077:
            raise RuntimeError('invalid common helper')
        data = source.read(65537)
    if len(data) > 65536 or hashlib.sha256(data).hexdigest() != COMMON_SHA:
        raise RuntimeError('common helper identity mismatch')
    module = types.ModuleType('fdec291_common')
    module.__file__ = str(COMMON)
    exec(compile(data, str(COMMON), 'exec'), module.__dict__)
    return module

def save(path, data):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as out:
        out.write(data)
        out.flush()
        os.fsync(out.fileno())

def copy_checked(common, source, target, digest, size):
    info = common.private(source)
    if info.st_size != size or common.sha(source) != digest:
        raise RuntimeError('protected source mismatch')
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as out, source.open('rb') as src:
        shutil.copyfileobj(src, out, length=1024 * 1024)
        out.flush()
        os.fsync(out.fileno())
    if target.stat().st_size != size or common.sha(target) != digest:
        raise RuntimeError('private cache copy mismatch')

def main():
    os.umask(0o077)
    if os.geteuid() != 0 or sys.version_info[:2] != (3, 13):
        raise RuntimeError('invalid private interpreter')
    common = load_common()
    common.private(ROOT, directory=True)
    group = common.isolation('fdec291-prepare')
    legacy = common.module('fdec291_legacy', common.LEGACY / 'run_case.py', LEGACY_SHA)
    runner = common.module('fdec291_runner', common.ROOT / 'run_case.py', RUNNER_SHA)
    selected, _, _, corpus_digest = legacy.inputs()
    q8 = runner.base_variants(selected)['q8']
    original = legacy.ORIGINAL
    manifest_path = original / 'manifest.bin'
    description_path = original / 'description.bin'
    for path in (manifest_path, description_path): common.private(path)
    if common.sha(manifest_path) != legacy.MANIFEST_SHA or common.sha(description_path) != DESC_SHA:
        raise RuntimeError('original metadata mismatch')
    manifest = json.loads(manifest_path.read_bytes())
    files = manifest['files']
    mapping = {
        'base/base-f16.gguf':'base',
        'providers/833_step650/classifier-f16.gguf':'merged833',
        'providers/1234_step960/classifier-f16.gguf':'merged1234',
        'providers/833_step650/adapter-f16.gguf':'adapter833',
        'providers/1234_step960/adapter-f16.gguf':'adapter1234',
        'runtime-contract.json':'contract',
        'security/spam/model.safetensors':None,
        'security/phishing/model.safetensors':None,
        'security/spam/calibration.json':None,
        'security/phishing/calibration.json':None,
    }
    cache = ROOT / 'cache'
    cache.mkdir(mode=0o700)
    copied = {}
    for logical, role in mapping.items():
        matches = [row for row in files if row['path'] == logical]
        if len(matches) != 1: raise RuntimeError('ambiguous original component')
        row = matches[0]
        digest, size = row['sha256'], row['size']
        source = selected[role][0] if role else original / 'cache' / (digest + Path(logical).suffix)
        target = cache / (digest + Path(logical).suffix)
        if target.exists():
            if target.stat().st_size != size or common.sha(target) != digest: raise RuntimeError('cache alias mismatch')
        else:
            copy_checked(common, source, target, digest, size)
        copied[logical] = {'sha256':digest, 'size':size, 'source':str(source)}
    q8path, q8digest, q8size = q8
    copy_checked(common, q8path, cache / (q8digest + '.gguf'), q8digest, q8size)
    save(ROOT/'manifest.bin', manifest_path.read_bytes())
    save(ROOT/'description.bin', description_path.read_bytes())
    save(ROOT/'metadata.json', json.dumps({'q8_sha256':q8digest,'q8_size':q8size},sort_keys=True).encode())
    invented = {'source':'newly-invented','body':secrets.token_hex(16)+chr(0xE4)+secrets.token_hex(8),
                'subject':secrets.token_hex(12),'system':secrets.token_hex(16)}
    save(ROOT/'invented.json', json.dumps(invented,ensure_ascii=True,sort_keys=True).encode())
    first, second = selected['adapter833'][1], selected['adapter1234'][1]
    lines = ['fdec-private-shared-guard/v1', f'general-833 {q8digest} {first}',
             f'general-1234 {q8digest} {second}', f'security {q8digest} -']
    save(ROOT/'guard-list.txt', ('\n'.join(lines)+'\n').encode('ascii'))
    after, _, _, corpus_after = legacy.inputs()
    if after != selected or runner.base_variants(after)['q8'] != q8 or corpus_after != corpus_digest:
        raise RuntimeError('source inputs changed during staging')
    if common.sha(manifest_path) != legacy.MANIFEST_SHA or common.sha(description_path) != DESC_SHA:
        raise RuntimeError('source metadata changed during staging')
    events = {k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
    if any(events.get(k,-1) != 0 for k in ('oom','oom_kill','max')): raise RuntimeError('resource failure')
    report = {'schema':'fdec291-preparation/v1','phase':'complete','real_mail':False,
              'manifest_sha256':legacy.MANIFEST_SHA,'description_sha256':DESC_SHA,
              'corpus_sha256':corpus_digest,'components':copied,
              'q8':{'source':str(q8path),'sha256':q8digest,'size':q8size},
              'invented_sha256':common.sha(ROOT/'invented.json'),
              'guard_list_sha256':common.sha(ROOT/'guard-list.txt'), 'events':events}
    save(ROOT/'preparation.json', json.dumps(report,sort_keys=True,separators=(',',':')).encode('ascii'))
    print('Private selected Q8 inputs verified and staged.')

if __name__ == '__main__':
    main()
