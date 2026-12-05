#!/usr/bin/env python3
"""Run each protected synthetic provider case once, sequentially."""
import json
import os
import subprocess
import sys
from pathlib import Path
import run_provider as diagnostic

ROOT = diagnostic.ROOT
CASES = [(role, fmt) for role in ('provider_833', 'provider_1234') for fmt in ('F16', 'Q8', 'Q4')]


def verify_inputs():
    for role, fmt in CASES:
        path, digest, length, _ = diagnostic.input_identity(role, fmt)
        if path.stat().st_size != length or diagnostic.sha(path) != digest:
            raise RuntimeError('model source changed')
    prompt = diagnostic.ORIGINAL / (diagnostic.PROMPT_SHA + '.json')
    if diagnostic.sha(prompt) != diagnostic.PROMPT_SHA:
        raise RuntimeError('descriptor changed')
    subprocess.run(['sha256sum', '-c', '/root/fdec273-security-v2-20261205/native-libraries.sha256'],
                   check=True, stdout=subprocess.DEVNULL)


def main():
    os.umask(0o077)
    if os.geteuid() != 0:
        raise RuntimeError('root required')
    verify_inputs()
    for role, fmt in CASES:
        case = role + '-' + fmt
        if any((ROOT / (case + suffix)).exists() for suffix in ('.bin', '.json', '.stderr')):
            raise RuntimeError('case already attempted: ' + case)
        print('Starting ' + case, flush=True)
        command = ['systemd-run', '--unit=fdec274-provider-' + case, '--wait', '--collect',
                   '--property=MemoryMax=5G', '--property=MemorySwapMax=0', '--property=CPUQuota=200%',
                   '--property=TasksMax=64', '--property=PrivateNetwork=yes',
                   '--property=RestrictAddressFamilies=AF_ALG', '--property=LimitCORE=0',
                   '--property=StandardOutput=null',
                   '--property=StandardError=file:' + str(ROOT / (case + '-supervisor.stderr')),
                   '/usr/bin/python3', str(ROOT / 'run_provider.py'), role, fmt]
        subprocess.run(command, check=True)
        print('Completed ' + case, flush=True)
    verify_inputs()
    corpus = diagnostic.sha(ROOT / 'corpus.bin')
    for role, fmt in CASES:
        record = json.loads((ROOT / (role + '-' + fmt + '.json')).read_bytes())
        if record['corpus_sha256'] != corpus:
            raise RuntimeError('corpus binding mismatch')
    print('All sources and corpus bindings verified after generation.', flush=True)


if __name__ == '__main__':
    main()
