#!/usr/bin/env python3
"""Exercise the normal-library verifier against real and synthetic hard links."""
import hashlib
import json
import os
import types
from pathlib import Path

ROOT = Path('/root/fdec298-context-20261206-v2')
MANIFEST_SHA = '4401420a7b576fb210e266c0978c3e0d120b740de1d4839da77bb0dbbbd128eb'


def load(path,digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise RuntimeError('checked code changed')
    module = types.ModuleType('fdec298_link_test')
    module.__file__ = str(path)
    exec(compile(raw,str(path),'exec'),module.__dict__)
    return module


def main():
    os.umask(0o077)
    if os.geteuid() != 0:
        raise RuntimeError('private root required')
    raw = (ROOT/'code-sha256.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA:
        raise RuntimeError('original code manifest changed')
    code = json.loads(raw)
    prep = load(ROOT/'private_prepare.py',code['private_prepare.py'])
    prep.private(ROOT,True)
    prep.previous().load_old().load_old().load_common().isolation('fdec298v2-normalcheck')
    candidate = ROOT/'normal_check_runner.py'
    prep.private(candidate)
    expected = (ROOT/'normal_check_runner.sha256').read_text('ascii').strip()
    runner = load(candidate,expected)
    existing = runner.normal_library(prep,ROOT/'target-normal')
    if not existing['path'].endswith('.rlib'):
        raise RuntimeError('existing Cargo artifact rejected')
    fixture = ROOT/'normal-helper-fixture'
    fixture.mkdir(mode=0o700)
    target = fixture/'target'
    (target/'release/deps').mkdir(parents=True,mode=0o700)
    library = target/'release/deps/libfdemailclassifier_core-synthetic.rlib'
    library.write_bytes(b'owned technical fixture')
    os.chmod(library,0o600)
    alias = target/'release/libfdemailclassifier_core.rlib'
    os.link(library,alias)
    if runner.normal_library(prep,target)['sha256'] != hashlib.sha256(b'owned technical fixture').hexdigest():
        raise RuntimeError('valid owned links rejected')
    os.link(library,fixture/'unexpected-third-link')
    try:
        runner.normal_library(prep,target)
    except RuntimeError:
        pass
    else:
        raise RuntimeError('unexpected third link accepted')
    result = {'schema':'fdec298-normalcheck/v1','phase':'complete',
              'existing_cargo_checked':True,'owned_two_links_checked':True,'third_link_rejected':True}
    fd = os.open(ROOT/'normalcheck.json',os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w',encoding='ascii') as file:
        json.dump(result,file,sort_keys=True)
        file.flush()
        os.fsync(file.fileno())
    print('Normal library hard-link checks passed.')


if __name__ == '__main__':
    main()
