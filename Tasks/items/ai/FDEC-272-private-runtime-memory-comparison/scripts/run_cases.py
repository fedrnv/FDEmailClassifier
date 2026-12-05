#!/usr/bin/env python3
"""Run unique, sequential startup measurements in isolated systemd units."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path('/root/fdec272-release-20261205')
WORKER = ROOT / 'source/Tasks/items/ai/FDEC-272-private-runtime-memory-comparison/scripts/startup_case.py'
PYTHON = Path('/root/fdec267-quantization-20261205/venv/bin/python')
CASES = ROOT / 'cases'


def available():
    for line in Path('/proc/meminfo').read_text(encoding='ascii').splitlines():
        if line.startswith('MemAvailable:'):
            fields = line.split()
            return int(fields[1]) * 1024
    raise RuntimeError('available memory unknown')


def record(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n', encoding='ascii')
    os.replace(temporary, path)


def case(name, mask):
    label = f'{name}-{mask}'
    target = CASES / (label + '.json')
    if target.exists():
        raise RuntimeError('case already attempted')
    if available() < 11 * 1024**3:
        raise RuntimeError('insufficient host headroom')
    stderr = CASES / (label + '.stderr')
    if stderr.exists():
        raise RuntimeError('case output already exists')
    unit = 'fdec272-release-' + label
    command = ['/usr/bin/systemd-run', '--wait', '--unit=' + unit,
               '--property=MemoryMax=9663676416', '--property=MemorySwapMax=0',
               '--property=CPUQuota=200%', '--property=TasksMax=128',
               '--property=RuntimeMaxSec=1200', '--property=PrivateNetwork=yes',
               '--property=RestrictAddressFamilies=AF_ALG',
               '--property=ProtectSystem=strict', '--property=ReadWritePaths=' + str(ROOT),
               '--property=NoNewPrivileges=yes', '--property=PrivateTmp=yes',
               '--property=StandardInput=null', '--property=StandardOutput=null',
               '--property=StandardError=file:' + str(stderr),
               '/usr/bin/env', '-i', 'PATH=/usr/bin:/bin', 'LC_ALL=C',
               str(PYTHON), '-B', str(WORKER), name, str(mask)]
    process = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, timeout=1250, check=False)
    if not target.is_file():
        return {'format': name, 'mask': mask, 'phase': 'no_result', 'unit_exit': process.returncode}
    result = json.loads(target.read_bytes())
    if result.get('format') != name or result.get('mask') != mask:
        raise RuntimeError('case identity mismatch')
    result['unit_exit'] = process.returncode
    return result


def main():
    os.umask(0o077)
    if sys.argv[1:] == ['--technical']:
        result = case('TECH', 7)
        print('Technical preflight:', result.get('phase'), flush=True)
        return 0 if result.get('phase') == 'complete' and result['unit_exit'] == 0 else 1
    if sys.argv[1:] != ['--measure']:
        raise RuntimeError('invalid mode')
    technical = json.loads((CASES / 'TECH-7.json').read_bytes())
    if technical.get('phase') != 'complete':
        raise RuntimeError('technical preflight did not pass')
    summary_path = ROOT / 'measurement-progress.json'
    if summary_path.exists():
        raise RuntimeError('measurement already attempted')
    summary = {'phase': 'running', 'cases': [], 'test_authority': True,
               'real_mail': False, 'classification_attempted': False}
    record(summary_path, summary)
    # Measure the smallest full set first; a later F16 resource failure must
    # not prevent collection of the more relevant quantized observations.
    for name in ('Q4', 'Q8', 'F16'):
        for mask in (7, 1, 2, 4, 3, 5, 6):
            result = case(name, mask)
            summary['cases'].append(result)
            record(summary_path, summary)
            print(name, mask, result.get('phase'), flush=True)
            if result.get('phase') != 'complete' or result['unit_exit'] != 0:
                summary['phase'] = 'stopped_after_case_failure'
                record(summary_path, summary)
                return 1
    summary['phase'] = 'complete'
    record(summary_path, summary)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
