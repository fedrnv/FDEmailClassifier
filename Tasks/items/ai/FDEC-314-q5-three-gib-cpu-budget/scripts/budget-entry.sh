#!/bin/bash
# The caller must independently verify this script against its published SHA-256.
set -euo pipefail
umask 077
[[ $# == 4 && ( $1 == start || $1 == finish ) && ( $2 == preflight || $2 == short || $2 == long ) && $3 =~ ^[0-9a-f]{64}$ && $4 =~ ^[0-9a-f]{64}$ ]]
python=/root/fdec267-quantization-20261205/venv/bin/python
real=/root/fdec032-candidate-linux-20261204/python/cpython-3.13.5-linux-x86_64-gnu/bin/python3.13
controller=/root/fdec314-q5-three-gib-20261207/code-v1/budget_controller.py
[[ $(readlink -f -- "$python") == "$real" && ! -L "$real" ]]
[[ $(stat -c '%u %a' -- "$real") == '0 755' ]]
[[ $(sha256sum -- "$real" | cut -d ' ' -f 1) == 0eba26d5f04a3673ee264ca406ef286d5025da098c1a24987a8118c23d69153c ]]
[[ $(stat -c '%u %a %h' -- "$controller") == '0 600 1' && ! -L "$controller" ]]
[[ $(sha256sum -- "$controller" | cut -d ' ' -f 1) == "$4" ]]
exec /usr/bin/env -i HOME=/root PATH=/usr/bin:/bin LC_ALL=C.UTF-8 "$python" -I -B "$controller" "$1" "$2" "$3"
