#!/bin/sh
# Run each fixed synthetic probe in its own bounded, socket-free cgroup.
set -eu
root=/root/fdec267-quantization-20261205
for name in 833-F16 833-Q8 833-Q4 1234-F16 1234-Q8 1234-Q4; do
    systemd-run --wait --collect --unit="fdec267-provider-v2-$name" \
        --property=MemoryMax=4G --property=MemorySwapMax=0 \
        --property=CPUQuota=200% --property=TasksMax=64 \
        --property=RuntimeMaxSec=360 --property=PrivateNetwork=yes \
        --property=RestrictAddressFamilies=AF_ALG --property=ProtectSystem=strict \
        --property=ReadWritePaths="$root" --property=PrivateTmp=yes \
        --property=StandardOutput=null --property="StandardError=file:$root/provider-$name-unit.err" \
        /usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C \
        "$root/venv/bin/python" -I -B "$root/provider_compare_v1.py" "$name"
done
