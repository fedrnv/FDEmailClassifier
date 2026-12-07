#!/usr/bin/env python3
"""Bind private profile cases to published helpers and inspected installed wheels."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import time
import types
import zipfile

ROOT = Path('/root/fdec316-single-vcpu-q5-20261207')
ENV_ROOT = Path('/root/fdec315-selected-q5-python-20261207')
CODE = ROOT / 'case-code-v1'
WORK = ENV_ROOT / 'diagnostic-build-v1'
FILES = {
    'profile_probe.py': '86e20c7d73199ab6632bd5549ceae109368e69b93886e8382e4725189bcae4db',
    'guard_check.py': '419ff316e9a52becb409a0df49a7185fe53a6cd656bea2b636844b7b62da2945',
    'selected_fixture.py': '28298d98864220adcce2af77da67e12f1dc5e75f287631a85c103f462f70c7b0',
    'verify_prior.py': 'ea479e27d27bcd763d6bf5b59e28a119ffc2a5b8de32b07729039cc260cf40b7',
    'trace_accounting.py': 'f760b102bf8df70456e4c9c54801859b214b6223a1b83e6915949ab39bcf9437',
}
CASES = ('selftestgate', 'deny1', 'short7', 'short5', 'long7')
WHEEL = 'fdemailclassifier-0.0.0-cp313-cp313-linux_x86_64.whl'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path, limit):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) & 0o022 or path.resolve(strict=True) != path):
        raise RuntimeError('invalid case input')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as stream:
        opened = os.fstat(stream.fileno())
        data = stream.read(limit + 1)
        after = os.fstat(stream.fileno())
    identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_nlink)
    if identity(info) != identity(opened) or identity(opened) != identity(after) or len(data) > limit:
        raise RuntimeError('case input changed')
    return data


def check_code():
    if set(path.name for path in CODE.iterdir()) != set(FILES):
        raise RuntimeError('case code inventory differs')
    result = {}
    for name, expected in FILES.items():
        result[name] = read(CODE / name, 1024 * 1024)
        if sha(result[name]) != expected:
            raise RuntimeError('case helper differs')
    return result


def check_installed(mode):
    environment = ENV_ROOT / ('diag-env-' + mode + '-v1')
    if Path(sys.prefix).resolve() != environment:
        raise RuntimeError('unexpected case interpreter')
    ledger_bytes = read(WORK / 'inspection-v1.json', 16384)
    pin = read(WORK / 'inspection-pin-v1.txt', 128).decode('ascii').strip()
    if re.fullmatch('[0-9a-f]{64}', pin) is None or sha(ledger_bytes) != pin:
        raise RuntimeError('diagnostic inspection pin differs')
    ledger = json.loads(ledger_bytes)[mode]
    wheel = WORK / ('wheels-' + mode) / WHEEL
    wheel_bytes = read(wheel, 32 * 1024 * 1024)
    if sha(wheel_bytes) != ledger['wheel_sha256']:
        raise RuntimeError('diagnostic wheel differs')
    package = environment / 'lib/python3.13/site-packages/fdemailclassifier'
    extensions = list(package.glob('_native.*.so'))
    if len(extensions) != 1:
        raise RuntimeError('unexpected installed extension')
    native = read(extensions[0], 32 * 1024 * 1024)
    wrapper = read(package / '__init__.py', 1024 * 1024)
    if sha(native) != ledger['extension_sha256']:
        raise RuntimeError('installed diagnostic extension differs')
    with zipfile.ZipFile(io.BytesIO(wheel_bytes)) as archive:
        if (sha(native) != sha(archive.read(ledger['extension_path']))
                or sha(wrapper) != sha(archive.read('fdemailclassifier/__init__.py'))):
            raise RuntimeError('installed diagnostic package differs')
    return {'wheel': sha(wheel_bytes), 'native': sha(native), 'wrapper': sha(wrapper),
            'ledger': sha(ledger_bytes)}


def private_read(path, limit):
    info = path.lstat()
    if stat.S_IMODE(info.st_mode) & 0o077:
        raise RuntimeError('private case file is accessible')
    return read(path, limit)


def check_empty_pycache(case):
    # -B disables bytecode writes, but it does not disable reading old pyc.
    # A unique, empty -X pycache_prefix makes the actual package import use
    # the authenticated source bytes without touching earlier environments.
    folder = ROOT / ('case-' + case + '-v1') / 'empty-pycache'
    info = folder.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700
            or folder.resolve(strict=True) != folder or sys.pycache_prefix != str(folder)
            or not sys.dont_write_bytecode or any(folder.iterdir())):
        raise RuntimeError('invalid bytecode isolation')


def save(path, data):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def validate_intent(value, case):
    if (not isinstance(value, dict) or set(value) != {'schema', 'case', 'nonce'}
            or value['schema'] != 'fdec316-case-intent/v1' or value['case'] != case
            or not isinstance(value['nonce'], str) or re.fullmatch('[0-9a-f]{64}', value['nonce']) is None):
        raise ValueError('invalid case intent')
    return value


def gate(case, binding):
    folder = ROOT / ('case-' + case + '-v1')
    info = folder.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700
            or folder.resolve(strict=True) != folder):
        raise RuntimeError('invalid private case directory')
    intent = validate_intent(json.loads(private_read(folder / 'intent.json', 16384)), case)
    invocation = os.environ.get('INVOCATION_ID', '')
    if re.fullmatch('[0-9a-f]{32}', invocation) is None:
        raise RuntimeError('missing unit invocation')
    ready = {'schema': 'fdec316-case-gate/v1', 'case': case, 'nonce': intent['nonce'],
             'pid': os.getpid(), 'invocation': invocation, 'binding': binding}
    ready_bytes = json.dumps(ready, sort_keys=True, separators=(',', ':')).encode('ascii')
    save(folder / 'ready.json', ready_bytes)
    deadline = time.monotonic() + 60
    while True:
        try:
            approval = private_read(folder / 'gate.json', 16384)
            break
        except FileNotFoundError:
            if time.monotonic() >= deadline:
                raise RuntimeError('case gate timed out')
            time.sleep(0.1)
    if (time.monotonic() >= deadline or approval != ready_bytes
            or validate_intent(json.loads(private_read(folder / 'intent.json', 16384)), case) != intent
            or time.monotonic() >= deadline):
        raise RuntimeError('case gate differs')
    return folder, ready, ready_bytes


def main():
    if (os.geteuid() != 0 or sys.version_info[:2] != (3, 13) or sys.flags.isolated != 1
            or len(sys.argv) != 2 or sys.argv[1] not in CASES):
        raise RuntimeError('invalid profile bootstrap')
    for path in (ROOT, CODE):
        info = path.lstat()
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700
                or path.resolve(strict=True) != path):
            raise RuntimeError('invalid private code directory')
    case = sys.argv[1]
    code = check_code()
    if any(name in sys.modules for name in ('verify_prior', 'guard_check', 'selected_fixture', 'trace_accounting')):
        raise RuntimeError('unexpected preloaded helper')
    verifier = types.ModuleType('verify_prior')
    verifier.__file__ = str(CODE / 'verify_prior.py')
    exec(compile(code['verify_prior.py'], verifier.__file__, 'exec'), verifier.__dict__)
    verifier.UNIT = 'fdec316-case-' + case + '-v1'
    verifier.check_isolation()
    group = Path('/sys/fs/cgroup/system.slice') / (verifier.UNIT + '.service')
    if ((group / 'memory.max').read_text(encoding='ascii').strip() != str(3 * 1024**3)
            or (group / 'memory.swap.max').read_text(encoding='ascii').strip() != '0'):
        raise RuntimeError('unexpected memory limits')
    quota = (group / 'cpu.max').read_text(encoding='ascii').split()
    if (len(quota) != 2 or not all(value.isdecimal() for value in quota)
            or int(quota[0]) <= 0 or int(quota[0]) != int(quota[1])):
        raise RuntimeError('unexpected CPU quota')
    sys.modules['verify_prior'] = verifier
    for name in ('guard_check', 'selected_fixture', 'trace_accounting'):
        module = types.ModuleType(name)
        module.__file__ = str(CODE / (name + '.py'))
        exec(compile(code[name + '.py'], module.__file__, 'exec'), module.__dict__)
        sys.modules[name] = module
    mode = 'default' if case.startswith('deny') else 'private'
    before = check_installed(mode)
    check_empty_pycache(case)
    if any(name == 'fdemailclassifier' or name.startswith('fdemailclassifier.') for name in sys.modules):
        raise RuntimeError('unexpected preloaded diagnostic package')
    import fdemailclassifier as fdec
    from fdemailclassifier import _native
    environment = ENV_ROOT / ('diag-env-' + mode + '-v1')
    package = environment / 'lib/python3.13/site-packages/fdemailclassifier'
    native_files = list(package.glob('_native.*.so'))
    if (len(native_files) != 1 or Path(fdec.__file__).resolve() != package / '__init__.py'
            or Path(_native.__file__).resolve() != native_files[0]
            or sha(read(package / '__init__.py', 1024 * 1024)) != before['wrapper']
            or sha(read(native_files[0], 32 * 1024 * 1024)) != before['native']):
        raise RuntimeError('unexpected imported diagnostic package')
    synthetic = case == 'selftestgate'
    gate_state = gate(case, before)
    namespace = {'__name__': 'fdec316_probe_fixture' if synthetic else '__main__',
                 '__file__': str(CODE / 'profile_probe.py')}
    exec(compile(code['profile_probe.py'], namespace['__file__'], 'exec'), namespace)
    if synthetic:
        if namespace['selected_roles'](5) != ('provider_833', 'base_encoder'):
            raise RuntimeError('synthetic profile selection differs')
        trace = (b'FDEC315 input=0 event=begin\nFDEC315 phase=first\nFDEC315 role=0 general=begin\n'
                 b'FDEC315 native=guard-enter\nFDEC315 native=tokenize-enter\nFDEC315 native=generate-enter\n'
                 b'FDEC315 role=0 general=ok origin=UncalibratedModel attempts=1\n'
                 b'FDEC315 phase=end\nFDEC315 input=0 event=end\n')
        if sys.modules['trace_accounting'].account(trace, 1, 1, {0: 'valid'})['full_paths'] != 1:
            raise RuntimeError('synthetic trace accounting differs')
    if check_code() != code or check_installed(mode) != before:
        raise RuntimeError('case inputs changed')
    check_empty_pycache(case)
    if gate_state is not None:
        folder, ready, ready_bytes = gate_state
        os.fsync(2)
        trace = private_read(folder / 'trace.log', 16 * 1024 * 1024)
        records = b'' if synthetic else private_read(folder / 'records.jsonl', 2 * 1024 * 1024)
        receipt = {'schema': 'fdec316-case-receipt/v1', 'case': case, 'nonce': ready['nonce'],
                   'pid': ready['pid'], 'invocation': ready['invocation'], 'binding': before,
                   'gate_sha256': sha(ready_bytes), 'trace_sha256': sha(trace),
                   'records_sha256': sha(records), 'synthetic': synthetic}
        save(folder / 'receipt.json', json.dumps(receipt, sort_keys=True, separators=(',', ':')).encode('ascii'))


if __name__ == '__main__':
    main()
