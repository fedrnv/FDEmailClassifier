#!/usr/bin/env python3
"""One bounded startup only; never classify or expose model contents."""
import errno
import hashlib
import json
import os
import resource
import socket
import stat
import sys
import time
from pathlib import Path

ROOT = Path('/root/fdec277-profile-v2-20261205')
DATA = Path('/root/fdec272-release-20261205')
PACKAGE = Path('/root/fdec276-profile-20261205/source/bindings/python/python')
CASES = ROOT / 'cases'
NAMES = ('provider_833', 'provider_1234', 'base_encoder')
MAX_BYTES = 9 * 1024**3


def sha(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def memory():
    values = {}
    for line in Path('/proc/self/status').read_text(encoding='ascii').splitlines():
        key, _, value = line.partition(':')
        if key in ('VmRSS', 'VmHWM'):
            fields = value.split()
            if len(fields) == 2 and fields[1] == 'kB':
                values[key] = int(fields[0]) * 1024
    return values


def isolation():
    group_line = Path('/proc/self/cgroup').read_text(encoding='ascii').strip()
    if not group_line.startswith('0::/system.slice/fdec277-profile-v2-'):
        raise RuntimeError('unexpected cgroup')
    group = Path('/sys/fs/cgroup') / group_line[4:]
    limit = int((group / 'memory.max').read_text(encoding='ascii'))
    swap = int((group / 'memory.swap.max').read_text(encoding='ascii'))
    if limit != MAX_BYTES or swap != 0:
        raise RuntimeError('memory limits missing')
    for family in (socket.AF_INET, socket.AF_INET6, socket.AF_UNIX):
        try:
            probe = socket.socket(family, socket.SOCK_STREAM)
        except OSError as exc:
            if exc.errno in (errno.EPERM, errno.EACCES, errno.EAFNOSUPPORT):
                continue
            raise
        probe.close()
        raise RuntimeError('network sockets not restricted')
    for descriptor in Path('/proc/self/fd').iterdir():
        try:
            if stat.S_ISSOCK(descriptor.stat().st_mode):
                raise RuntimeError('inherited socket')
        except FileNotFoundError:
            pass
    return group


def save(path, result):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(result, sort_keys=True, separators=(',', ':')) + '\n', encoding='ascii')
    os.replace(temporary, path)


def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    if len(sys.argv) != 4 or sys.argv[1] not in ('TECH', 'F16', 'Q8', 'Q4') or sys.argv[3] not in ('full', 'profiled'):
        raise RuntimeError('invalid case')
    name, mask_text, mode = sys.argv[1:]
    mask = int(mask_text)
    if not 1 <= mask <= 7:
        raise RuntimeError('invalid profile')
    roles = tuple(role for i, role in enumerate(NAMES) if mask & (1 << i))
    directory = DATA / ('cache-' + name)
    result_path = CASES / f'{name}-{mask}-{mode}.json'
    if result_path.exists():
        raise RuntimeError('case already exists')
    result = {'format': name, 'mask': mask, 'mode': mode, 'roles': list(roles), 'phase': 'preflight',
              'test_authority': True, 'real_mail': False, 'classification_attempted': False}
    save(result_path, result)
    group = None
    runtime = None
    try:
        if os.geteuid() != 0 or stat.S_IMODE(ROOT.stat().st_mode) != 0o700:
            raise RuntimeError('private test root required')
        group = isolation()
        fixture = json.loads((directory / 'authority.json').read_bytes())
        if fixture.pop('marker') != 'SYNTHETIC TEST AUTHORITY; NOT AN ADMISSION':
            raise RuntimeError('test authority marker missing')
        for field in ('issuer_public_key', 'grant', 'grant_signature', 'status', 'status_signature'):
            fixture[field] = bytes.fromhex(fixture[field])
        manifest = (directory / 'manifest.bin').read_bytes()
        description = (directory / 'description.bin').read_bytes()
        if hashlib.sha256(manifest).hexdigest() != fixture['manifest_sha256']:
            raise RuntimeError('synthetic manifest mismatch')
        expected_native = (ROOT / 'native.sha256').read_text(encoding='ascii').strip()
        if sha(PACKAGE / 'fdemailclassifier/_native.so') != expected_native:
            raise RuntimeError('runtime binary identity mismatch')
        sys.path.insert(0, str(PACKAGE))
        import fdemailclassifier as fdec
        if Path(fdec._native.__file__).resolve() != (PACKAGE / 'fdemailclassifier/_native.so').resolve():
            raise RuntimeError('runtime path mismatch')
        if any(value.startswith('_synthetic_') for value in dir(fdec._native)):
            raise RuntimeError('test-enabled runtime is not allowed')
        result['phase'] = 'candidate'
        result['initial_memory'] = memory()
        save(result_path, result)
        start = time.monotonic()
        candidate = fdec.prepare_candidate(str(directory), 1509347328, 6 * 1024**3,
                                           manifest, fixture['manifest_sha256'], description,
                                           'und', fixture, shared_model_snapshots=True,
                                           model_roles=roles if mode == 'profiled' else None)
        result['candidate_seconds'] = round(time.monotonic() - start, 3)
        result['candidate_budget_bytes'] = candidate.snapshot_budget()[0]
        result['candidate_memory'] = memory()
        result['candidate_cgroup_current_bytes'] = int((group / 'memory.current').read_text(encoding='ascii'))
        result['phase'] = 'native_preparation'
        save(result_path, result)
        start = time.monotonic()
        bundle = candidate.prepare_native(fixture, model_roles=roles)
        result['native_preparation_seconds'] = round(time.monotonic() - start, 3)
        result['native_budget_bytes'] = candidate.snapshot_budget()[0]
        if result['native_budget_bytes'] != result['candidate_budget_bytes']:
            raise RuntimeError('unexpected second native reservation')
        result['phase'] = 'runtime_start'
        save(result_path, result)
        start = time.monotonic()
        runtime = bundle.start_host_controlled(fixture, context_tokens=2048, threads=2,
                                               queue_capacity=1, startup_timeout_seconds=300,
                                               request_timeout_seconds=300, model_roles=roles)
        result['runtime_start_seconds'] = round(time.monotonic() - start, 3)
        result['started_memory'] = memory()
        result['phase'] = 'complete'
    except Exception as exc:
        result['failure_stage'] = result['phase']
        result['phase'] = 'failed'
        result['error_type'] = type(exc).__name__
    finally:
        if runtime is not None:
            try:
                runtime.close()
            except Exception:
                result['close_failed'] = True
        result['process_peak_rss_bytes'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
        if group is not None:
            try:
                result['cgroup_peak_bytes'] = int((group / 'memory.peak').read_text(encoding='ascii'))
                result['memory_events'] = {key: int(value) for key, value in
                                           (line.split() for line in (group / 'memory.events').read_text().splitlines())}
            except (OSError, ValueError):
                result['cgroup_metrics_unavailable'] = True
        save(result_path, result)
    return 0 if result['phase'] == 'complete' and not result.get('close_failed') else 1


if __name__ == '__main__':
    raise SystemExit(main())
