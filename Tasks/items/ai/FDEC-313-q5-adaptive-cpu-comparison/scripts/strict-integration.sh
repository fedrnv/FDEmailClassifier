#!/usr/bin/env bash
# Run a synthetic integration with the pinned real parser in a clean process.
set -euo pipefail
umask 077
ulimit -c 0
root=/root/fdec313-q5-adaptive-v2-20261207
code="$root/strict-integration-inputs-v3"
test "$#" -eq 1
[[ "$1" =~ ^[0-9a-f]{64}$ ]]
test -d "$root" && test ! -L "$root"
test "$(stat -c %u "$root")" = 0 && test "$(stat -c %a "$root")" = 700
test -d "$code" && test ! -L "$code"
test "$(stat -c %u "$code")" = 0 && test "$(stat -c %a "$code")" = 700
python=/root/fdec267-quantization-20261205/venv/bin/python
expected_python=/root/fdec032-candidate-linux-20261204/python/cpython-3.13.5-linux-x86_64-gnu/bin/python3.13
test "$(readlink -f "$python")" = "$expected_python"
test -f "$expected_python" && test ! -L "$expected_python"
test "$(stat -c %u "$expected_python")" = 0
mode=$(stat -c %a "$expected_python")
(( (8#$mode & 8#022) == 0 ))
test "$(sha256sum "$expected_python" | cut -d ' ' -f 1)" = 0eba26d5f04a3673ee264ca406ef286d5025da098c1a24987a8118c23d69153c
cd "$code"
test "$(sha256sum inputs.sha256 | cut -d ' ' -f 1)" = "$1"
python3 -I -B - <<'PY'
import os, stat
from pathlib import Path
expected = {'strict_parser.py', 'case_accounting.py', 'trace_parser.py',
            'test_case_accounting.py', 'test_trace_parser.py',
            'strict_integration.py', 'strict-integration.sh'}
entries = Path('inputs.sha256').read_text(encoding='ascii').splitlines()
names = []
for line in entries:
    digest, separator, name = line.partition('  ')
    if not separator or len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
        raise RuntimeError('invalid integration manifest')
    names.append(name)
if len(names) != len(expected) or set(names) != expected:
    raise RuntimeError('integration manifest inventory mismatch')
if {p.name for p in Path('.').iterdir()} != expected | {'inputs.sha256'}:
    raise RuntimeError('integration directory inventory mismatch')
for path in Path('.').iterdir():
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) & 0o022:
        raise RuntimeError('invalid integration code file')
PY
sha256sum --check inputs.sha256
set -C
"$python" -I -B strict_integration.py "$root/strict-parser-integration-v3" 2> "$root/strict-integration-error-v3.log"
sha256sum --check inputs.sha256
test "$(sha256sum inputs.sha256 | cut -d ' ' -f 1)" = "$1"
