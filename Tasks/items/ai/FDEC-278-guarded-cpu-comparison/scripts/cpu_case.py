#!/usr/bin/env python3
"""One isolated guarded CPU runtime, two synthetic requests, no output disclosure."""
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

ROOT = Path('/root/fdec278-cpu-v2-20261205')
CACHE = ROOT / 'cache'
ROLE = ('provider_833',)
MAX_BYTES = 5 * 1024**3


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def isolation():
    line = Path('/proc/self/cgroup').read_text(encoding='ascii').strip()
    if not line.startswith('0::/system.slice/fdec278-case-v2-'):
        raise RuntimeError('unexpected cgroup')
    group = Path('/sys/fs/cgroup') / line[4:]
    if int((group/'memory.max').read_text()) != MAX_BYTES or int((group/'memory.swap.max').read_text()) != 0:
        raise RuntimeError('memory limits missing')
    quota, period = map(int, (group/'cpu.max').read_text().split())
    if quota > period * 2 or int((group/'pids.max').read_text()) > 128:
        raise RuntimeError('CPU limits missing')
    if os.stat('/proc/self/ns/net').st_ino == os.stat('/proc/1/ns/net').st_ino:
        raise RuntimeError('network namespace is not private')
    for family in (socket.AF_INET, socket.AF_INET6, socket.AF_UNIX):
        try:
            probe = socket.socket(family, socket.SOCK_STREAM)
        except OSError as exc:
            if exc.errno in (errno.EPERM, errno.EACCES, errno.EAFNOSUPPORT):
                continue
            raise
        probe.close()
        raise RuntimeError('socket restriction missing')
    for fd in Path('/proc/self/fd').iterdir():
        try:
            if stat.S_ISSOCK(fd.stat().st_mode):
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
    if len(sys.argv) != 2 or sys.argv[1] not in ('baseline', 'avx2'):
        raise RuntimeError('invalid case')
    mode = sys.argv[1]
    target = ROOT / ('case-' + mode + '.json')
    if target.exists():
        raise RuntimeError('case already attempted')
    result = {'mode': mode, 'phase': 'preflight', 'requests': [], 'test_authority': True,
              'real_mail': False, 'profile': list(ROLE)}
    save(target, result)
    group = classifier = None
    try:
        if os.geteuid() != 0 or stat.S_IMODE(ROOT.stat().st_mode) != 0o700:
            raise RuntimeError('private root required')
        group = isolation()
        if mode == 'avx2':
            required = {'sse4_2', 'avx', 'avx2', 'fma', 'f16c', 'bmi2', 'xsave'}
            lines = Path('/proc/cpuinfo').read_text(encoding='ascii').splitlines()
            sets = [set(line.split(':', 1)[1].split()) for line in lines if line.startswith('flags')]
            if not sets or any(not required <= flags for flags in sets):
                raise RuntimeError('required host CPU features missing')
        fixture = json.loads((CACHE/'authority.json').read_bytes())
        if fixture.pop('marker') != 'SYNTHETIC TEST AUTHORITY; NOT AN ADMISSION':
            raise RuntimeError('test authority marker missing')
        for field in ('issuer_public_key', 'grant', 'grant_signature', 'status', 'status_signature'):
            fixture[field] = bytes.fromhex(fixture[field])
        manifest = (CACHE/'manifest.bin').read_bytes()
        description = (CACHE/'description.bin').read_bytes()
        if hashlib.sha256(manifest).hexdigest() != fixture['manifest_sha256']:
            raise RuntimeError('manifest mismatch')
        package = ROOT / ('pkg-' + mode)
        ext = package / 'fdemailclassifier/_native.so'
        if sha(ext) != (ROOT / (mode + '.sha256')).read_text(encoding='ascii').strip():
            raise RuntimeError('extension identity mismatch')
        sys.path.insert(0, str(package))
        import fdemailclassifier as fdec
        if Path(fdec._native.__file__).resolve() != ext.resolve():
            raise RuntimeError('runtime path mismatch')
        if any(name.startswith('_synthetic_') for name in dir(fdec._native)):
            raise RuntimeError('synthetic native exports forbidden')
        result['phase'] = 'candidate'
        start = time.monotonic()
        candidate = fdec.prepare_candidate(str(CACHE), 1509347328, 6 * 1024**3, manifest,
                                           fixture['manifest_sha256'], description, 'und', fixture,
                                           shared_model_snapshots=True, model_roles=ROLE)
        result['candidate_seconds'] = round(time.monotonic()-start, 3)
        result['snapshot_budget_bytes'] = candidate.snapshot_budget()[0]
        result['phase'] = 'native_preparation'
        save(target, result)
        bundle = candidate.prepare_native(fixture, model_roles=ROLE)
        result['phase'] = 'startup'
        save(target, result)
        start = time.monotonic()
        classifier = fdec.Classifier.from_host_bundle(bundle, fixture, context_tokens=2048,
                     threads=2, queue_capacity=1, startup_timeout_seconds=300,
                     request_timeout_seconds=300, model_roles=ROLE)
        result['startup_seconds'] = round(time.monotonic()-start, 3)
        inputs_path = ROOT/'inputs.json'
        inputs_digest = sha(inputs_path)
        if inputs_digest != (ROOT/'inputs.sha256').read_text(encoding='ascii').split()[0]:
            raise RuntimeError('synthetic input identity mismatch')
        result['inputs_sha256'] = inputs_digest
        inputs = json.loads(inputs_path.read_bytes())
        if not isinstance(inputs, list) or len(inputs) != 2:
            raise RuntimeError('synthetic input count mismatch')
        result['phase'] = 'requests'
        save(target, result)
        for index, row in enumerate(inputs):
            started = time.monotonic()
            observation = {'index': index}
            try:
                pending = classifier.submit_bound(row['subject'], row['body'], html=False, attempts=1).wait()
                bound = pending.bind(row['subject'], row['body'], candidate, fixture,
                                     html=False, model_roles=ROLE)
                parsed = fdec.parse_result(bound.classification_json(fixture, model_roles=ROLE))
                observation.update({'outcome': 'schema_valid', 'status': parsed['status'],
                                    'topic_count': len(parsed['topics'])})
            except Exception as exc:
                observation.update({'outcome': 'error', 'error_type': type(exc).__name__})
            observation['seconds'] = round(time.monotonic()-started, 3)
            result['requests'].append(observation)
            save(target, result)
        result['phase'] = 'complete'
    except Exception as exc:
        result.update({'failure_stage': result['phase'], 'phase': 'failed',
                       'error_type': type(exc).__name__})
    finally:
        if classifier is not None:
            try:
                classifier.close()
            except Exception:
                result['close_failed'] = True
        result['process_peak_rss_bytes'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
        if group is not None:
            result['cgroup_peak_bytes'] = int((group/'memory.peak').read_text())
            result['memory_events'] = {k:int(v) for k,v in
                (line.split() for line in (group/'memory.events').read_text().splitlines())}
        save(target, result)
    return 0 if result['phase'] == 'complete' and not result.get('close_failed') else 1


if __name__ == '__main__':
    raise SystemExit(main())
