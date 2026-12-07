#!/usr/bin/env bash
# Offline installation of two private diagnostic wheels; no model is loaded.
set -euo pipefail
umask 077
root=/root/fdec315-selected-q5-python-20261207
prior=/root/fdec032-quantized-python-20261207
work="$root/diagnostic-build-v1"
wheel=fdemailclassifier-0.0.0-cp313-cp313-linux_x86_64.whl
python="$prior/packaging-env-v1/bin/python"
[[ ! -e "$root/diag-env-private-v1" && ! -e "$root/diag-env-default-v1" ]]
for mode in default private; do
    path="$work/wheels-$mode/$wheel"
    "$python" -I -B -c 'import hashlib,json,sys; p=sys.argv[1]; d=json.load(open(sys.argv[2])); assert hashlib.sha256(open(p,"rb").read()).hexdigest()==d[sys.argv[3]]["wheel_sha256"]' \
        "$path" "$work/inspection-v1.json" "$mode"
    "$python" -I -m venv "$root/diag-env-$mode-v1"
    "$root/diag-env-$mode-v1/bin/python" -I -B -m pip install --no-index --no-deps "$path" >"$root/diag-install-$mode-v1.log" 2>&1
done
printf '%s\n' complete >"$root/diag-installed-v1"
