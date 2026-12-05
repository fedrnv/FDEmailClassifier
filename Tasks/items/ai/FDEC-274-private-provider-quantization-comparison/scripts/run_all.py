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
    diagnostic.verify_backend(ROOT / 'native-provider-probe')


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
        command = ['systemd-run', '--unit=fdec274-provider-v2-' + case, '--wait', '--collect',
                   '--property=MemoryMax=5G', '--property=MemorySwapMax=0', '--property=CPUQuota=200%',
                   '--property=TasksMax=64', '--property=PrivateNetwork=yes',
                   '--property=RestrictAddressFamilies=AF_ALG', '--property=LimitCORE=0', '--property=RuntimeMaxSec=1900',
                   '--property=StandardOutput=null',
                   '--property=StandardError=file:' + str(ROOT / (case + '-supervisor.stderr')),
                   '--setenv=OMP_NUM_THREADS=2', '--setenv=OMP_DYNAMIC=FALSE',
                   '--setenv=LD_LIBRARY_PATH=', '--setenv=LD_PRELOAD=',
                   '/usr/bin/python3', str(ROOT / 'run_provider.py'), role, fmt]
        subprocess.run(command, check=True)
        report_path, output_path = ROOT / (case + '.json'), ROOT / (case + '.bin')
        if not report_path.is_file() or not output_path.is_file():
            raise RuntimeError('unit ended without completed report: ' + case)
        report = json.loads(report_path.read_bytes())
        if (report['role'] != role or report['format'] != fmt or report['inputs'] != 16 or
                report['output_sha256'] != diagnostic.sha(output_path) or
                report['corpus_sha256'] != diagnostic.sha(ROOT / 'corpus.bin')):
            raise RuntimeError('completed report mismatch: ' + case)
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
