#!/usr/bin/env python3
"""Run the technical preflight and the two private cases once, in order."""
import hashlib
import importlib.util
import json
import os
import stat
import subprocess
from pathlib import Path

ROOT = Path('/root/fdec283-adapter-20261206')
OLD = Path('/root/fdec282-microbatch-20261205')
PYTHON = '/root/fdec267-quantization-20261205/venv/bin/python'
HELPER_SHA = '8b902d14a528c773a203085b3143500f0e19638bca9073265676a910e2e93756'
SCRIPTS = {
    'run_case.py': '683d3cc8437e7f23d1426e1081c44fc0d2bc562084c5ddbd5a1df64d2dbfe780',
    'aggregate.py': '9692a31d0749f5ab2bd162fd9be0b875bbe6b09e194899dae8f7ea51fff7b81c',
    'build_probe.py': '02671cea191c370876e4fba78254f546bd312133bd440fcd5eae9c0f5b524014',
    'clean_gguf.py': '62486e74e3ab53a5b16178b00fd496603d50d88ee4941050be8e464cdcf8f317',
    'unit_state.py': HELPER_SHA,
}


def verify_scripts():
    for name, expected in SCRIPTS.items():
        path = ROOT/name
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o022 or path.resolve(strict=True) != path:
            raise RuntimeError('invalid diagnostic script')
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise RuntimeError('diagnostic script identity mismatch')


def load_script(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def save(path, data, initial=False):
    target = path if initial else path.with_suffix('.tmp')
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as f:
        json.dump(data, f, sort_keys=True)
    if not initial:
        os.replace(target, path)


def available():
    for line in Path('/proc/meminfo').read_text(encoding='ascii').splitlines():
        if line.startswith('MemAvailable:'):
            return int(line.split()[1]) * 1024
    raise RuntimeError('memory headroom unavailable')


def main():
    os.umask(0o077)
    if os.geteuid() != 0:
        raise RuntimeError('private root required')
    for path in (Path('/root'), ROOT, OLD):
        info = path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700 or path.resolve(strict=True) != path:
            raise RuntimeError('invalid private workspace')
    if os.path.lexists(ROOT/'__pycache__'):
        raise RuntimeError('unexpected diagnostic bytecode cache')
    verify_scripts()
    helper = ROOT/'unit_state.py'
    if hashlib.sha256(helper.read_bytes().replace(b'\r\n', b'\n')).hexdigest() != HELPER_SHA:
        raise RuntimeError('unit-state helper changed')
    terminal = load_script('unit_state', helper).terminal
    aggregate = load_script('aggregate', ROOT/'aggregate.py')
    summary = ROOT/'matrix.json'
    if summary.exists():
        raise RuntimeError('matrix already attempted')
    status = {'phase': 'running', 'real_mail': False, 'cases': [], 'harness_sha256': SCRIPTS}
    save(summary, status, initial=True)
    verify_scripts()
    verified = subprocess.run(['/usr/bin/python3', '-I', '-B', str(ROOT/'build_probe.py'), 'verify'],
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    if verified.returncode != 0:
        status['phase'] = 'build_before_failed'; save(summary, status); return 1
    for mode in ('technical', 'technical-shared', 'separate', 'shared'):
        if available() < 10 * 1024**3:
            status['phase'] = 'stopped_insufficient_memory'; save(summary, status); return 1
        if any(os.path.lexists(ROOT/(mode+suffix)) for suffix in ('.json', '.bin', '.stderr', '-unit.stderr', '-controller.stderr')):
            status['phase'] = 'stopped_existing_case'; save(summary, status); return 1
        unit = 'fdec283-case-v2-' + mode
        entry = {'mode': mode, 'phase': 'starting'}
        status['cases'].append(entry); save(summary, status)
        command = ['/usr/bin/systemd-run', '--wait', '--collect', '--unit='+unit,
                   '--property=MemoryMax=9663676416', '--property=MemorySwapMax=0',
                   '--property=CPUQuota=200%', '--property=TasksMax=128', '--property=RuntimeMaxSec=3400',
                   '--property=PrivateNetwork=yes', '--property=RestrictAddressFamilies=AF_ALG',
                   '--property=ProtectSystem=strict', '--property=ReadWritePaths='+str(ROOT),
                   '--property=NoNewPrivileges=yes', '--property=PrivateTmp=yes', '--property=LimitCORE=0',
                   '--property=StandardInput=null', '--property=StandardOutput=null',
                   '--property=StandardError=file:'+str(ROOT/(mode+'-unit.stderr')),
                   '/usr/bin/env', '-i', 'PATH=/usr/bin:/bin', 'LC_ALL=C.UTF-8', PYTHON,
                   '-I', '-B', str(ROOT/'run_case.py'), mode]
        try:
            completed = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, timeout=3450, check=False)
        except subprocess.TimeoutExpired:
            entry['phase'] = 'timeout_reconciliation_required'; status['phase'] = 'stopped'; save(summary, status); return 1
        fd = os.open(ROOT/(mode+'-controller.stderr'), os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'wb') as f:
            f.write(completed.stderr)
        entry['exit_code'] = completed.returncode
        if not terminal(unit):
            entry['phase'] = 'unit_reconciliation_required'; status['phase'] = 'stopped'; save(summary, status); return 1
        report, data = ROOT/(mode+'.json'), ROOT/(mode+'.bin')
        if completed.returncode != 0 or not report.is_file() or not data.is_file():
            entry['phase'] = 'failed_or_partial'; status['phase'] = 'stopped'; save(summary, status); return 1
        record = json.loads(report.read_bytes())
        if record.get('mode') != mode or record.get('phase') != 'complete' or record.get('output_sha256') != hashlib.sha256(data.read_bytes()).hexdigest():
            entry['phase'] = 'invalid_report'; status['phase'] = 'stopped'; save(summary, status); return 1
        if mode == 'technical' and (not isinstance(record.get('tokenizer_check'), dict) or record['tokenizer_check'].get('matched') is not True or record['tokenizer_check'].get('field_count', 0) <= 0):
            entry['phase'] = 'tokenizer_check_failed'; status['phase'] = 'stopped'; save(summary, status); return 1
        entry['report_sha256'] = hashlib.sha256(report.read_bytes()).hexdigest()
        entry['output_sha256'] = record['output_sha256']
        if mode in ('technical', 'technical-shared'):
            try:
                parsed = aggregate.parse_binary(data.read_bytes())
            except (OSError, RuntimeError, ValueError):
                entry['phase'] = 'technical_format_failed'; status['phase'] = 'stopped'; save(summary, status); return 1
            if any(r['code'] != 0 for r in parsed['records']) or not aggregate.security_diff(parsed['first'], parsed['last'], 32).get('within_0_002'):
                entry['phase'] = 'technical_preflight_failed'; status['phase'] = 'stopped'; save(summary, status); return 1
            for role in (0, 1):
                reference = parsed['records'][role]
                for repeated in (r for r in parsed['records'][48:] if r['role'] == role):
                    if (reference['code'], reference['ended'], reference['raw']) != (repeated['code'], repeated['ended'], repeated['raw']):
                        entry['phase'] = 'technical_repeat_failed'; status['phase'] = 'stopped'; save(summary, status); return 1
        entry['phase'] = 'complete'; save(summary, status)
        print(mode, 'completed', flush=True)
    verify_scripts()
    verified = subprocess.run(['/usr/bin/python3', '-I', '-B', str(ROOT/'build_probe.py'), 'verify'],
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    if verified.returncode != 0:
        status['phase'] = 'build_after_failed'; save(summary, status); return 1
    status['phase'] = 'complete'; save(summary, status)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
