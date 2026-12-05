#!/usr/bin/env python3
"""Check that all feature flags alone do not enable a private guard list."""
import subprocess
from pathlib import Path
ROOT=Path('/root/fdec279-private-v3-20261205')
env={'PATH':'/usr/bin:/bin','CARGO_FEATURE_LLAMA_CPP':'1','CARGO_FEATURE_LLAMA_CPP_AVX2':'1',
     'CARGO_FEATURE_LLAMA_VULKAN':'1','CARGO_FEATURE_SYNTHETIC_FIXTURES':'1',
     'CARGO_CFG_TARGET_OS':'linux','CARGO_CFG_TARGET_ARCH':'x86_64'}
r=subprocess.run([str(ROOT/'build-script-check')],env=env,cwd=ROOT,stdin=subprocess.DEVNULL,
                 stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,check=False)
if r.returncode==0 or b'set FDEC_LLAMA_CPP_DIR' not in r.stderr or b'cargo:rustc-cfg=fdec_private_guard' in r.stdout:
    raise RuntimeError('feature flags unexpectedly changed private guard behavior')
print('PASS: all native feature flags without private input leave the private guard disabled.')
