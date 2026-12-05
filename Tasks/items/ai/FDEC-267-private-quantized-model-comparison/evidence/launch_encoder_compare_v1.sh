#!/bin/sh
# Keep each fixed fictional encoder probe in its own bounded cgroup.
set -eu
root=/root/fdec267-quantization-20261205
for kind in F16 Q8 Q4; do
    systemd-run --wait --collect --unit="fdec267-provider-v2-encoder-$kind" \
        --property=MemoryMax=4G --property=MemorySwapMax=0 \
        --property=CPUQuota=200% --property=TasksMax=64 \
        --property=RuntimeMaxSec=360 --property=PrivateNetwork=yes \
        --property=RestrictAddressFamilies=AF_ALG --property=ProtectSystem=strict \
        --property=ReadWritePaths="$root" --property=PrivateTmp=yes \
        --property=StandardOutput=null --property="StandardError=file:$root/encoder-$kind-unit.err" \
        /usr/bin/env -i PATH=/usr/bin:/bin LC_ALL=C \
        "$root/venv/bin/python" -I -B "$root/encoder_compare_v1.py" "$kind"
done
