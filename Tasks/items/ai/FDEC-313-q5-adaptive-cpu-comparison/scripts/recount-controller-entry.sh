#!/bin/bash
# The caller must independently verify this script against its published SHA-256.
set -euo pipefail
umask 077
[[ $# == 4 && ( $1 == start || $1 == finish ) && ( $2 == synthetic || $2 == recount ) && $3 =~ ^[0-9a-f]{64}$ && $4 =~ ^[0-9a-f]{64}$ ]]
python=/root/fdec267-quantization-20261205/venv/bin/python
real=/root/fdec032-candidate-linux-20261204/python/cpython-3.13.5-linux-x86_64-gnu/bin/python3.13
[[ $(readlink -f -- "$python") == "$real" && ! -L "$real" ]]
[[ $(stat -c '%u %a' -- "$real") == '0 755' ]]
[[ $(sha256sum -- "$real" | cut -d ' ' -f 1) == 0eba26d5f04a3673ee264ca406ef286d5025da098c1a24987a8118c23d69153c ]]
exec /usr/bin/env -i HOME=/root PATH=/usr/bin:/bin LC_ALL=C.UTF-8 "$python" -I -B - "$@" <<'PY'
import hashlib, json, os, re, stat, sys
from pathlib import Path

root = Path('/root/fdec313-q5-adaptive-v2-20261207')
code = root / 'recount-launcher-code-v2'
names = {'stage_controller.py', 'stage_lifecycle.py', 'unit_properties.py', 'stage_gate.py',
         'private_service.py', 'private_prepare.py', 'protected_inputs.py', 'guard_tools.py', 'private_records.py',
         'private_build.py', 'build_inputs.py', 'build_binding.py', 'build_records.py', 'preparation_binding.py',
         'positive_control.py', 'source_identity.py', 'bounded_child.py', 'offline_registry.py', 'check_technical.py',
         'case_controller.py', 'case_service.py', 'case_runner.py', 'case_inputs.py', 'case_io.py',
         'case_accounting.py', 'case_records.py', 'build_terminal_binding.py', 'strict_parser.py', 'trace_parser.py',
         'recount_controller.py', 'recount_service.py', 'recount_driver.py', 'case_aggregate.py', 'case_recount.py',
         'independent_recount.py'}

def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise RuntimeError('duplicate field')
        result[key] = value
    return result

def read(path):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) != 0o600 or info.st_size > 2097152
            or path.resolve(strict=True) != path):
        raise RuntimeError('invalid file')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        before = os.fstat(file.fileno())
        data = file.read(2097153)
        after = os.fstat(file.fileno())
    identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_nlink)
    if identity(info) != identity(before) or identity(before) != identity(after) or len(data) != info.st_size:
        raise RuntimeError('changed file')
    return data

try:
    action, mode, manifest_pin, controller_pin = sys.argv[1:]
    for directory in (Path('/root'), root, code):
        info = directory.lstat()
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700
                or directory.resolve(strict=True) != directory):
            raise RuntimeError('invalid directory')
    raw = read(code / 'code-manifest.json')
    if hashlib.sha256(raw).hexdigest() != manifest_pin:
        raise RuntimeError('manifest mismatch')
    manifest = json.loads(raw, object_pairs_hook=unique)
    if (not isinstance(manifest, dict) or set(manifest) != names
            or {p.name for p in code.iterdir()} != names | {'code-manifest.json'}
            or any(not isinstance(value, str) or re.fullmatch(r'[0-9a-f]{64}', value) is None
                   for value in manifest.values()) or manifest['recount_controller.py'] != controller_pin):
        raise RuntimeError('inventory mismatch')
    for name in sorted(names):
        if hashlib.sha256(read(code / name)).hexdigest() != manifest[name]:
            raise RuntimeError('code mismatch')
    path = code / 'recount_controller.py'
    sys.path.insert(0, str(code))
    sys.argv = [str(path), action, mode, manifest_pin]
    import runpy
    runpy.run_path(str(path), run_name='__main__')
except SystemExit:
    raise
except BaseException:
    print('Controller bootstrap refused.', file=sys.stderr)
    raise SystemExit(1)
PY
