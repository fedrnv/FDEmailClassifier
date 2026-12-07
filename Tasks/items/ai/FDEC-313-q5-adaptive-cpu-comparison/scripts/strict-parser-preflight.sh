#!/usr/bin/env bash
# Check the pinned strict parser with synthetic positive/negative controls.
set -euo pipefail
umask 077
ulimit -c 0
root=/root/fdec313-q5-adaptive-v2-20261207
test "$#" -eq 1
[[ "$1" =~ ^[0-9a-f]{64}$ ]]
test -d "$root" && test ! -L "$root"
test "$(stat -c %u "$root")" = 0 && test "$(stat -c %a "$root")" = 700
python=/root/fdec267-quantization-20261205/venv/bin/python
expected_python=/root/fdec032-candidate-linux-20261204/python/cpython-3.13.5-linux-x86_64-gnu/bin/python3.13
test "$(readlink -f "$python")" = "$expected_python"
test -f "$expected_python" && test ! -L "$expected_python"
test "$(stat -c %u "$expected_python")" = 0
mode=$(stat -c %a "$expected_python")
(( (8#$mode & 8#022) == 0 ))
test "$(sha256sum "$expected_python" | cut -d ' ' -f 1)" = 0eba26d5f04a3673ee264ca406ef286d5025da098c1a24987a8118c23d69153c
set -C
"$python" -I -B - "$root/strict_parser.py" "$root/strict-parser-preflight-v2" "$1" 2> "$root/strict-parser-error-v2.log" <<'PY'
import hashlib, os, stat, sys, types
from pathlib import Path
source, target, expected = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
info = source.lstat()
if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
        or stat.S_IMODE(info.st_mode) & 0o077 or source.resolve(strict=True) != source):
    raise RuntimeError('invalid loader file')
fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
with os.fdopen(fd, 'rb') as file:
    before = os.fstat(file.fileno())
    data = file.read()
    after = os.fstat(file.fileno())
if ((before.st_dev, before.st_ino, before.st_size, before.st_nlink)
        != (info.st_dev, info.st_ino, info.st_size, 1)
        or (after.st_dev, after.st_ino, after.st_size, after.st_nlink)
        != (before.st_dev, before.st_ino, before.st_size, 1)
        or hashlib.sha256(data).hexdigest() != expected):
    raise RuntimeError('loader identity mismatch')
module = types.ModuleType('fdec313_strict_parser')
module.__file__ = str(source)
exec(compile(data, str(source), 'exec'), module.__dict__)
module.prepare_and_load(target)
print('Pinned strict parser positive and negative controls passed.')
PY
