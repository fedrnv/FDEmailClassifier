#!/usr/bin/env bash
# Sequential, bounded, private tests on random technical Q5 and adapters only.
set -euo pipefail
set -C
umask 077
root=/root/fdec032-quantized-python-20261207
exec 3>"$root/python-technical-v1/verified-status-v2.txt"
for case in security fork 1 2 3 4 5 6 7; do
    rc=0
    systemd-run --wait --collect --quiet --unit="fdec032-verified-$case-v2" \
        --property=MemoryMax=4294967296 --property=MemorySwapMax=0 --property=CPUQuota=200% \
        --property=TasksMax=128 --property=LimitCORE=0 --property=UMask=0077 --property=PrivateNetwork=yes \
        --property=PrivateTmp=yes --property=StandardOutput=null --property=StandardError=null \
        --property=RuntimeMaxSec=300 /usr/bin/env PATH=/usr/bin:/bin LC_ALL=C.UTF-8 \
        FDEC_TEST_Q5K_1024=/root/fdec307-q5k-20261206-v2/random-q5k-wide.gguf \
        FDEC_TEST_LORA_833_1024=/root/fdec292-bound-roles-20261206/technical-adapter-833-1024.gguf \
        FDEC_TEST_LORA_1234_1024=/root/fdec292-bound-roles-20261206/technical-adapter-1234-1024.gguf \
        "FDEC_TEST_CASE=$case" "$root/wheel-test-env-technical-v1/bin/python" -I -B \
        "$root/installed_technical_runner_v2.py" || rc=$?
    printf '%s %d\n' "$case" "$rc" >&3
    if (( rc != 0 )); then
        printf 'Technical case failed; later cases were not started.\n' >&2
        exit "$rc"
    fi
done
printf 'Nine installed technical cases completed.\n'
