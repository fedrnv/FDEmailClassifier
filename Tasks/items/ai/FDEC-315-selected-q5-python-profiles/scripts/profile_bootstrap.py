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
import types
import zipfile

ROOT = Path('/root/fdec315-selected-q5-python-20261207')
CODE = ROOT / 'case-code-v1'
WORK = ROOT / 'diagnostic-build-v1'
FILES = {
    'profile_probe.py': '9ee43fbfa37b742dfb6e4b52d88cb44f9641b393fe7383965c3e9706beb1bff0',
    'guard_check.py': '419ff316e9a52becb409a0df49a7185fe53a6cd656bea2b636844b7b62da2945',
    'selected_fixture.py': '28298d98864220adcce2af77da67e12f1dc5e75f287631a85c103f462f70c7b0',
    'verify_prior.py': 'ea479e27d27bcd763d6bf5b59e28a119ffc2a5b8de32b07729039cc260cf40b7',
    'trace_accounting.py': 'f760b102bf8df70456e4c9c54801859b214b6223a1b83e6915949ab39bcf9437',
}
CASES = ('selftest', 'deny1', 'deny2', 'deny4', '1', '2', '3', '4', '5', '6', '7')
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
    environment = ROOT / ('diag-env-' + mode + '-v1')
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
    verifier.UNIT = 'fdec315-case-' + case + '-v1'
    verifier.check_isolation()
    sys.modules['verify_prior'] = verifier
    for name in ('guard_check', 'selected_fixture', 'trace_accounting'):
        module = types.ModuleType(name)
        module.__file__ = str(CODE / (name + '.py'))
        exec(compile(code[name + '.py'], module.__file__, 'exec'), module.__dict__)
        sys.modules[name] = module
    mode = 'default' if case.startswith('deny') else 'private'
    before = check_installed(mode)
    namespace = {'__name__': 'fdec315_probe_fixture' if case == 'selftest' else '__main__',
                 '__file__': str(CODE / 'profile_probe.py')}
    exec(compile(code['profile_probe.py'], namespace['__file__'], 'exec'), namespace)
    if case == 'selftest':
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


if __name__ == '__main__':
    main()
