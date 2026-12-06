#!/usr/bin/env python3
"""Prepare a hash-bound private copy; never emit protected identities."""
import hashlib
import importlib.util
import json
import os
import stat
import sys
import tarfile
import types
from pathlib import Path

ROOT = Path('/root/fdec302-selected-adaptive-20261206')
OLD = Path('/root/fdec298-context-20261206-v3')
SOURCE_COMMIT = '166158513b8f2690fc7f92438d12a59464810aba'
ARCHIVE_SHA = '100cbab31bcdd2dcfc6c41758a3a24911e46a872b6a0be5a0486df0b21a7af24'
OLD_PREPARE_SHA = '474ef3648ac8a45e3923e295955bd804a109d6dd83e40419109745e12bdc0c82'
OLD_CODE_SHA = '7b1d3b38463a5b663aef63bafd0e8aa4fc5c44a5420f9c34fbed2a78e3e31fbe'
PROBE = Path('Tasks/items/ai/FDEC-302-selected-adaptive-context-comparison/scripts/probe.rs')
ROUTE = Path('crates/core/src/runtime/selected/shared.rs')
SHIM = Path('crates/core/src/inference/native/shim.cpp')
PARENT = Path('crates/core/src/models/selected/tests/shared_binding_tests/quantized_native_tests.rs')
SCRIPTS = ('prepare.py','run.py','overlay.py','probe.rs','aggregate.py')


def sha(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def private(path, directory=False):
    info = path.lstat()
    if not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)):
        raise RuntimeError('invalid private object type')
    if info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077 or path.resolve(strict=True) != path:
        raise RuntimeError('invalid private object permissions')
    if not directory and info.st_nlink != 1:
        raise RuntimeError('unexpected linked private file')
    return info


def save(path, data):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())


def checked_read(path):
    info = private(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        opened = os.fstat(file.fileno())
        if (opened.st_dev, opened.st_ino, opened.st_nlink, opened.st_size) != (info.st_dev, info.st_ino, 1, info.st_size):
            raise RuntimeError('private file changed before reading')
        data = file.read()
        after = os.fstat(file.fileno())
        if (after.st_dev, after.st_ino, after.st_nlink, after.st_size) != (opened.st_dev, opened.st_ino, 1, opened.st_size):
            raise RuntimeError('private file changed during reading')
    return data


def module(path, digest, name):
    data = checked_read(path)
    if hashlib.sha256(data).hexdigest() != digest:
        raise RuntimeError('checked helper changed')
    result = types.ModuleType(name)
    result.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), result.__dict__)
    return result


def code():
    path = ROOT/'code-sha256.json'
    data = checked_read(path)
    expected = os.environ.get('FDEC302_CODE_SHA', '')
    if len(expected) != 64 or hashlib.sha256(data).hexdigest() != expected:
        raise RuntimeError('unpinned diagnostic code manifest')
    record = json.loads(data)
    if set(record) != set(SCRIPTS):
        raise RuntimeError('unexpected diagnostic scripts')
    for name in SCRIPTS:
        item = ROOT/name
        if hashlib.sha256(checked_read(item)).hexdigest() != record[name]:
            raise RuntimeError('diagnostic script changed')
    return record


def old():
    private(OLD, True)
    private(OLD/'code-sha256.json')
    if sha(OLD/'code-sha256.json') != OLD_CODE_SHA:
        raise RuntimeError('prior code manifest changed')
    return module(OLD/'private_prepare.py', OLD_PREPARE_SHA, 'fdec302_prior')


def previous():
    prior = old()
    result = prior.verify()
    # FDEC-298 established these three terminal stages on the same corpus.
    for name in ('build','baseline','small'):
        proof = OLD/(name+'-terminal.json')
        prior.private(proof)
        data = json.loads(proof.read_bytes())
        keys = ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus')
        if (data.get('phase') != 'complete' or data.get('mode') != name
                or data.get('code_sha256') != OLD_CODE_SHA
                or tuple(data.get('state',{}).get(k) for k in keys) != ('loaded','active','exited','success','1','0')):
            raise RuntimeError('prior terminal proof invalid')
    return result


def tree_digest(root):
    private(root, True)
    result = hashlib.sha256(b'fdec302-private-source-tree/v1\0')
    items = sorted(root.rglob('*'), key=lambda p: p.relative_to(root).as_posix())
    for path in items:
        rel = path.relative_to(root).as_posix().encode('utf-8')
        info = path.lstat()
        if stat.S_ISDIR(info.st_mode):
            private(path, True)
            result.update(b'D'+len(rel).to_bytes(4,'big')+rel)
        elif stat.S_ISREG(info.st_mode):
            private(path)
            result.update(b'F'+len(rel).to_bytes(4,'big')+rel+info.st_size.to_bytes(8,'big'))
            with path.open('rb') as file:
                result.update(hashlib.file_digest(file,'sha256').digest())
        else:
            raise RuntimeError('unexpected source entry')
    return result.hexdigest()


def guard_contents(selected_data, manifest, metadata):
    header = b'fdec-private-shared-guard/v1'
    def file_digest(name):
        matches = [item['sha256'] for item in manifest['files'] if item['path'] == name]
        if len(matches) != 1:
            raise RuntimeError('ambiguous selected adapter')
        return matches[0]
    base = metadata['q8_sha256']
    first = file_digest('providers/833_step650/adapter-f16.gguf')
    second = file_digest('providers/1234_step960/adapter-f16.gguf')
    selected_lines = [f'general-833 {base} {first}'.encode('ascii'),
                      f'general-1234 {base} {second}'.encode('ascii'),
                      f'security {base} -'.encode('ascii')]
    expected = [header]+selected_lines
    lines = selected_data.splitlines()
    if len(lines) != 4 or lines[0] != header or set(lines[1:]) != set(selected_lines):
        raise RuntimeError('selected guard is not the exact bound triple')
    technical_base = '197ec096c673f1839c3915268230f8d39abe1072d7b1321fd8ee9f43506084c7'
    technical_first = '50254df4061463b9d208e618645c2e123ab792c28df35dc326a8dee804d4fca1'
    technical_second = '34c08a3323105cc08549d00f0ddbe516723b1439932debf4da32556c1f812c57'
    expected.extend([f'general-833 {technical_base} {technical_first}'.encode('ascii'),
                     f'general-1234 {technical_base} {technical_second}'.encode('ascii'),
                     f'security {technical_base} -'.encode('ascii')])
    if len(set(expected[1:])) != 6:
        raise RuntimeError('selected and technical tuples overlap')
    return b'\n'.join(expected)+b'\n'


def guard():
    selected = Path('/root/fdec291-private-q8-guard-20261206/guard-list.txt')
    protected = selected.parent
    return guard_contents(checked_read(selected), json.loads(checked_read(protected/'manifest.bin')),
                          json.loads(checked_read(protected/'metadata.json')))


def verify():
    private(ROOT, True)
    scripts = code()
    private(ROOT/'preparation.json')
    prep = json.loads((ROOT/'preparation.json').read_bytes())
    if prep.get('schema') != 'fdec302-preparation/v1' or prep.get('phase') != 'complete':
        raise RuntimeError('preparation not complete')
    if prep['source_commit'] != SOURCE_COMMIT or sha(ROOT/'source.tar') != ARCHIVE_SHA:
        raise RuntimeError('source archive changed')
    if scripts != prep['scripts'] or tree_digest(ROOT/'source') != prep['source_tree_sha256']:
        raise RuntimeError('source or scripts changed')
    private(ROOT/'corpus.json')
    if (ROOT/'corpus.json').read_bytes() != (OLD/'corpus.json').read_bytes():
        raise RuntimeError('invented corpus changed')
    private(ROOT/'guard-list.txt')
    if (ROOT/'guard-list.txt').read_bytes() != guard():
        raise RuntimeError('guard changed')
    if previous() != prep['previous']:
        raise RuntimeError('prior protected inputs changed')
    return {'preparation_sha256':sha(ROOT/'preparation.json'), 'source_tree_sha256':prep['source_tree_sha256'],
            'corpus_sha256':sha(ROOT/'corpus.json'), 'guard_sha256':sha(ROOT/'guard-list.txt'),
            'source_archive_sha256':ARCHIVE_SHA, 'scripts':scripts}


def main():
    os.umask(0o077)
    if os.geteuid() != 0 or sys.argv[1:]:
        raise RuntimeError('invalid preparation request')
    private(ROOT, True)
    prior = old()
    prior.previous().load_old().load_old().load_common().isolation('fdec302-prepare')
    scripts = code()
    archive = ROOT/'source.tar'
    private(archive)
    if sha(archive) != ARCHIVE_SHA:
        raise RuntimeError('source archive identity mismatch')
    before = previous()
    destination = ROOT/'source'
    if any(os.path.lexists(ROOT/name) for name in ('source','corpus.json','guard-list.txt','preparation.json')):
        raise RuntimeError('prior preparation attempt needs reconciliation')
    destination.mkdir(mode=0o700)
    with tarfile.open(archive, 'r:') as tar:
        for item in tar.getmembers():
            if not (item.isfile() or item.isdir()) or Path(item.name).is_absolute() or '..' in Path(item.name).parts:
                raise RuntimeError('unsafe archive entry')
        tar.extractall(destination, filter='data')
    for path in destination.rglob('*'):
        info = path.lstat()
        if stat.S_ISDIR(info.st_mode):
            path.chmod(0o700)
        elif stat.S_ISREG(info.st_mode):
            path.chmod(0o700 if info.st_mode & 0o111 else 0o600)
        else:
            raise RuntimeError('unsafe extracted source')
    overlay = module(ROOT/'overlay.py', scripts['overlay.py'], 'fdec302_overlay')
    for rel, transform in ((ROUTE,overlay.rust_route),(SHIM,overlay.shim),(PARENT,overlay.include_probe)):
        target = destination/rel
        target.write_bytes(transform(target.read_bytes()))
    target = destination/PROBE
    target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    save(target, (ROOT/'probe.rs').read_bytes())
    save(ROOT/'corpus.json', (OLD/'corpus.json').read_bytes())
    save(ROOT/'guard-list.txt', guard())
    if previous() != before:
        raise RuntimeError('prior inputs changed while preparing')
    record = {'schema':'fdec302-preparation/v1','phase':'complete','source_commit':SOURCE_COMMIT,
              'source_tree_sha256':tree_digest(destination),'scripts':scripts,'previous':before}
    save(ROOT/'preparation.json', json.dumps(record,sort_keys=True,separators=(',',':')).encode())
    verify()
    print('Private source and protected inputs prepared.')


if __name__ == '__main__':
    main()
