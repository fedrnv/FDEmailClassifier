#!/usr/bin/env python3
"""Prepare a checked private source copy for the shared-context diagnostic."""
import hashlib
import json
import os
import shutil
import stat
import sys
import types
from pathlib import Path

ROOT = Path('/root/fdec298-context-20261206-v3')
OLD = Path('/root/fdec297-microbatch-shared-20261206-v2')
OLD_PREPARE_SHA = 'af8339add2566a3ea6783135bfbb0ba7962398c28ed32e887051a192fe61c75a'
OLD_CODE_SHA = '43b0e741c6ac0334681b45ee188cc6aad219bdc8aae288ecbeffd90faad092bb'
OVERLAY_SHA = '53ceaf0e89861c01072168d2db72f3c011ddc01d7ac39045b73a964c2e525874'
BOUNDARY_SHA = '13685e43f08d16f9272f4a505bdc6ced43b097e47a2166a2f0c13f25072d20a6'
ROUTE_TEST_SHA = 'da50d1d322636339a40d3396b8ffbf0b13df2f1a499ff654efc277c088e17e9d'
PROBE = Path('Tasks/items/ai/FDEC-294-private-q8-worker-profile-comparison/scripts/worker_probe.rs')
ROUTE = Path('crates/core/src/runtime/selected/shared.rs')
TESTS = Path('crates/core/src/inference/tests.rs')
SHIM = Path('crates/core/src/inference/native/shim.cpp')
MODES = ('prepare','build','default','baseline','small')
FIELDS = ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus')


def sha(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file,'sha256').hexdigest()


def private(path, directory=False):
    info = path.lstat()
    if not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)):
        raise RuntimeError('invalid private object type')
    if info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077 or path.resolve(strict=True) != path:
        raise RuntimeError('invalid private object permissions')
    if not directory and info.st_nlink != 1:
        raise RuntimeError('linked private object')


def save(path, data):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd,'wb') as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())


def module(path, digest, name):
    private(path)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise RuntimeError('checked helper changed')
    result = types.ModuleType(name)
    result.__file__ = str(path)
    exec(compile(data,str(path),'exec'),result.__dict__)
    return result


def previous():
    return module(OLD/'private_prepare.py',OLD_PREPARE_SHA,'fdec298_prior')


def overlay():
    code = ROOT/'code-sha256.json'
    private(code)
    manifest = json.loads(code.read_bytes())
    if manifest.get('overlay.py') != OVERLAY_SHA:
        raise RuntimeError('overlay manifest changed')
    return module(ROOT/'overlay.py',OVERLAY_SHA,'fdec298_overlay')


def previous_evidence():
    prior = previous()
    result = prior.verify()
    code = OLD/'code-sha256.json'
    private(code)
    if sha(code) != OLD_CODE_SHA:
        raise RuntimeError('prior code manifest changed')
    for mode in MODES:
        proof = OLD/(mode+'-terminal.json')
        artifact = OLD/('preparation.json' if mode == 'prepare' else
                        'build-attestation.json' if mode == 'build' else mode+'-case.json')
        private(proof)
        private(artifact)
        record = json.loads(proof.read_bytes())
        state = record.get('state',{})
        if (record.get('schema') != 'fdec297-terminal/v1' or record.get('phase') != 'complete'
                or record.get('mode') != mode or record.get('unit') != 'fdec297v2-'+mode
                or record.get('code_sha256') != OLD_CODE_SHA or record.get('artifact_sha256') != sha(artifact)
                or tuple(state.get(k) for k in FIELDS) != ('loaded','active','exited','success','1','0')
                or state.get('ControlGroup') not in ('','/system.slice/fdec297v2-'+mode+'.service')
                or os.path.lexists(OLD/(mode+'-start-uncertain.json'))):
            raise RuntimeError('prior terminal proof invalid')
    prep = json.loads((OLD/'preparation.json').read_bytes())
    build = json.loads((OLD/'build-attestation.json').read_bytes())
    old_case = json.loads((OLD/'small-case.json').read_bytes())
    output = OLD/'case-small/profile-7.jsonl'
    private(output)
    if (prep.get('inputs') != result or build.get('inputs') != result or old_case.get('inputs') != result
            or old_case.get('output_sha256') != sha(output)
            or old_case.get('build_sha256') != sha(OLD/'build-attestation.json')
            or old_case.get('binary_sha256') != build['builds']['small']['sha256']):
        raise RuntimeError('prior baseline evidence changed')
    return {'prior':result,'prior_case_sha256':sha(OLD/'small-case.json'),
            'prior_output_sha256':sha(output),'prior_build_sha256':sha(OLD/'build-attestation.json'),
            'prior_code_sha256':OLD_CODE_SHA}


def transformed(rel, original):
    diagnostic = overlay()
    if rel == PROBE:
        return diagnostic.probe(original)
    if rel == ROUTE:
        return diagnostic.route(original,(ROOT/'route_probe.rs').read_bytes())
    if rel == TESTS:
        return diagnostic.boundary(original,(ROOT/'boundary_probe.rs').read_bytes())
    if rel == SHIM:
        return diagnostic.guard(original)
    return original


def verify_source():
    source, old = ROOT/'source', OLD/'source'
    private(source,True)
    expected = {p.relative_to(old) for p in old.rglob('*')}
    actual = {p.relative_to(source) for p in source.rglob('*')}
    if actual != expected:
        raise RuntimeError('source inventory changed')
    for rel in expected:
        current, previous_path = source/rel, old/rel
        private(current,previous_path.is_dir())
        if previous_path.is_dir():
            continue
        data = previous_path.read_bytes()
        if rel in (PROBE,ROUTE,TESTS,SHIM):
            data = transformed(rel,data)
        if current.read_bytes() != data:
            raise RuntimeError('source content changed')


def verify():
    private(ROOT,True)
    for name in ('overlay.py','boundary_probe.rs','route_probe.rs','code-sha256.json'):
        private(ROOT/name)
    if sha(ROOT/'boundary_probe.rs') != BOUNDARY_SHA or sha(ROOT/'route_probe.rs') != ROUTE_TEST_SHA:
        raise RuntimeError('diagnostic test changed')
    record = previous_evidence()
    private(ROOT/'corpus.json')
    if (ROOT/'corpus.json').read_bytes() != (OLD/'corpus.json').read_bytes():
        raise RuntimeError('invented corpus changed')
    verify_source()
    return {'previous':record,'corpus_sha256':sha(ROOT/'corpus.json'),
            'probe_sha256':sha(ROOT/'source'/PROBE),'route_sha256':sha(ROOT/'source'/ROUTE),
            'tests_sha256':sha(ROOT/'source'/TESTS),'shim_sha256':sha(ROOT/'source'/SHIM),'overlay_sha256':sha(ROOT/'overlay.py'),
            'boundary_sha256':sha(ROOT/'boundary_probe.rs'),'route_test_sha256':sha(ROOT/'route_probe.rs')}


def main():
    os.umask(0o077)
    if os.geteuid() != 0 or sys.argv[1:]:
        raise RuntimeError('invalid preparation request')
    private(ROOT,True)
    prior = previous()
    prior.load_old().load_old().load_common().isolation('fdec298v3-prepare')
    before = previous_evidence()
    if any(os.path.lexists(ROOT/name) for name in ('source','corpus.json','preparation.json')):
        raise RuntimeError('existing preparation requires reconciliation')
    shutil.copytree(OLD/'source',ROOT/'source',symlinks=False)
    for rel in (PROBE,ROUTE,TESTS,SHIM):
        target = ROOT/'source'/rel
        target.write_bytes(transformed(rel,target.read_bytes()))
    save(ROOT/'corpus.json',(OLD/'corpus.json').read_bytes())
    record = verify()
    if record['previous'] != before:
        raise RuntimeError('prior evidence changed during preparation')
    save(ROOT/'preparation.json',json.dumps({'schema':'fdec298-preparation/v1',
         'phase':'complete','test_only':True,'inputs':record},sort_keys=True).encode())
    print('Private context comparison inputs prepared and verified.')


if __name__ == '__main__':
    main()
