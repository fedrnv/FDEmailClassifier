#!/usr/bin/env bash
# Offline isolated installation of ordinary and private local development wheels.
set -euo pipefail
umask 077
root=/root/fdec315-selected-q5-python-20261207
prior=/root/fdec032-quantized-python-20261207
wheel=fdemailclassifier-0.0.0-cp313-cp313-linux_x86_64.whl
python="$prior/packaging-env-v1/bin/python"
private="$root/private-build-v1/wheels/$wheel"
ordinary="$prior/wheels-linux-optimized-v1/$wheel"
[[ ! -e "$root/env-private-v1" && ! -e "$root/env-default-v1" ]]
[[ $(sha256sum "$ordinary" | cut -d' ' -f1) == 994cdf1c809c1938876f7b10553f4aa12c3703afef3a49bc8c6391612ff8c6a5 ]]
"$python" -I -B -c 'import hashlib,json,sys; p=sys.argv[1]; d=json.load(open(sys.argv[2])); assert hashlib.sha256(open(p,"rb").read()).hexdigest()==d["wheel_sha256"]' \
    "$private" "$root/private-build-v1/inspection-v1.json"
"$python" -I -m venv "$root/env-private-v1"
"$python" -I -m venv "$root/env-default-v1"
"$root/env-private-v1/bin/python" -I -B -m pip install --no-index --no-deps "$private" >"$root/install-private-v1.log" 2>&1
"$root/env-default-v1/bin/python" -I -B -m pip install --no-index --no-deps "$ordinary" >"$root/install-default-v1.log" 2>&1
printf '%s\n' complete >"$root/installed-v1"
