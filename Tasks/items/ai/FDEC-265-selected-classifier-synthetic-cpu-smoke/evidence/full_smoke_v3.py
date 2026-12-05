#!/usr/bin/env python3
"""Run one isolated synthetic-message check; never log model output."""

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

ROOT = Path('/root/fdec265-full-smoke-20261205')
CACHE = ROOT / 'cache'
PACKAGE = Path('/root/fdec032-extended-startup-20261205/source/bindings/python/python')
EXTENSION = PACKAGE / 'fdemailclassifier/_native.so'
EXTENSION_SHA = '9182e1480b355bde2e4f1e451e68f0dfa2844f5c420e616b2634f4d107c5b0d6'
WRAPPER_SHA = '458463181f2cf08602dfeda5c2accce3fd8abe2c53bf1890e6e869eb0f871e47'
MANIFEST_SHA = 'c5c9711c7c0e2fb8155ca8337cccf50c16de0e2300179540e1af407c8f024689'
DESCRIPTION_SHA = '5406ce2eac1606d55371e0429e8fc820062c2887deb7c0456d7c1de5448c1249'
FILES = {
    '7177e7cb16cfc4990b496e30ab8aaf2352372daf5b4f988c1b0c881d723f5734.gguf': 1198182240,
    'af411bd55069c6f3e7c70b92bb8dd1d897a270b666687cd0e828cfb27266f30f.gguf': 1198182240,
    '6d77a71f2c00533fe715b0bc3da14cbc648f98400fa830810d503193807f857e.gguf': 1509347328,
    '09e43e81d3fab86b2f7f0de295f635479d0fddf62c33007c72970a02a89bc94c.json': 3821,
    '8712e96ea778f99e61f9fc0fe115f90c9e262a0addd9a460f9b6fa70d802af71.safetensors': 4251,
    '3986d55f8b83e5a56ead33692b2017c59a4e173092d3e4818ec2ec36df6314d8.safetensors': 4251,
    'f128dfde32c3ae62e720bd08927d2db2cf28b6ebdf672cf6990b2a9072cc46b3.json': 6055,
    '0abde56d2b09dde97a95724817e0afbdbba84e6851e990c14399f4194764113f.json': 6028,
}
SUBJECT = 'Synthetic meeting'
BODY = 'A fictional meeting is scheduled for Tuesday.'


def sha(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def secure(path, directory=False):
    info = path.lstat()
    expected_type = stat.S_ISDIR if directory else stat.S_ISREG
    if not expected_type(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077:
        raise RuntimeError('private permissions invalid')


def save(value):
    tmp = ROOT / 'progress-attempt-3.tmp'
    with tmp.open('w', encoding='ascii') as out:
        json.dump(value, out, sort_keys=True, separators=(',', ':'))
    os.replace(tmp, ROOT / 'progress-attempt-3.json')


def cgroup_limits():
    line = Path('/proc/self/cgroup').read_text(encoding='ascii').strip()
    if not line.startswith('0::/system.slice/fdec265-'):
        raise RuntimeError('unexpected cgroup')
    group = Path('/sys/fs/cgroup') / line[4:]
    limit = int((group / 'memory.max').read_text(encoding='ascii').strip())
    swap = int((group / 'memory.swap.max').read_text(encoding='ascii').strip())
    if not 8 * 1024**3 < limit <= 12 * 1024**3 or swap != 0:
        raise RuntimeError('missing memory isolation')
    for family in (socket.AF_INET, socket.AF_INET6):
        try:
            trial = socket.socket(family, socket.SOCK_STREAM)
        except OSError as exc:
            if exc.errno in (errno.EPERM, errno.EACCES, errno.EAFNOSUPPORT):
                continue
            raise
        trial.close()
        raise RuntimeError('network address family is not restricted')
    return group, limit


def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    started = time.monotonic()
    result = {'test_authority': True, 'real_mail': False, 'phase': 'resource_check'}
    classifier = None
    group = None
    try:
        if os.geteuid() != 0:
            raise RuntimeError('expected isolated root process')
        secure(ROOT, True)
        secure(CACHE, True)
        group, limit = cgroup_limits()
        result['memory_max_bytes'] = limit
        result['phase'] = 'identity_check'
        save(result)
        for path, digest in ((ROOT / 'manifest.bin', MANIFEST_SHA),
                             (ROOT / 'description.bin', DESCRIPTION_SHA)):
            secure(path)
            if sha(path) != digest:
                raise RuntimeError('metadata identity mismatch')
        for name, size in FILES.items():
            path = CACHE / name
            secure(path)
            if path.stat().st_size != size or sha(path) != name.split('.')[0]:
                raise RuntimeError('component identity mismatch')
        if sha(EXTENSION) != EXTENSION_SHA or sha(PACKAGE / 'fdemailclassifier/__init__.py') != WRAPPER_SHA:
            raise RuntimeError('CPU extension or wrapper identity mismatch')
        fixture_path = ROOT / 'synthetic-test-authority.json'
        secure(fixture_path)
        signed = json.loads(fixture_path.read_text(encoding='ascii'))
        if signed.pop('marker') != 'SYNTHETIC TEST AUTHORITY; NOT AN ADMISSION':
            raise RuntimeError('missing synthetic-only marker')
        for name in ('issuer_public_key', 'grant', 'grant_signature', 'status', 'status_signature'):
            signed[name] = bytes.fromhex(signed[name])
        sys.path.insert(0, str(PACKAGE))
        import fdemailclassifier as fdec
        if (Path(fdec.__file__).resolve() != (PACKAGE / 'fdemailclassifier/__init__.py').resolve()
                or Path(fdec._native.__file__).resolve() != EXTENSION.resolve()):
            raise RuntimeError('unexpected Python module path')
        if any(name.startswith('_synthetic_') for name in dir(fdec._native)):
            raise RuntimeError('unexpected synthetic native extension')
        manifest = (ROOT / 'manifest.bin').read_bytes()
        description = (ROOT / 'description.bin').read_bytes()
        result['phase'] = 'prepare_candidate'
        save(result)
        candidate = fdec.prepare_candidate(str(CACHE), 1509347328, 8 * 1024**3,
                                           manifest, MANIFEST_SHA, description, 'und', signed)
        result['phase'] = 'prepare_native'
        save(result)
        bundle = candidate.prepare_native(signed)
        result['phase'] = 'start_classifier'
        save(result)
        classifier = fdec.Classifier.from_host_bundle(bundle, signed, context_tokens=2048,
                       threads=2, queue_capacity=1, startup_timeout_seconds=300,
                       request_timeout_seconds=300)
        result['phase'] = 'classify'
        save(result)
        pending = classifier.submit_bound(SUBJECT, BODY, html=False, attempts=1).wait()
        bound = pending.bind(SUBJECT, BODY, candidate, signed, html=False)
        parsed = fdec.parse_result(bound.classification_json(signed))
        result.update({'phase': 'complete', 'schema_valid': True, 'status': parsed['status'],
                       'topic_count': len(parsed['topics'])})
    except Exception as exc:
        result.update({'failure_stage': result['phase'], 'phase': 'failed',
                       'error_type': type(exc).__name__})
    finally:
        if classifier is not None:
            try:
                classifier.close()
            except Exception:
                result['close_failed'] = True
        result['seconds'] = round(time.monotonic() - started, 2)
        if group is not None:
            try:
                result['memory_peak_bytes'] = int((group / 'memory.peak').read_text(encoding='ascii'))
            except (OSError, ValueError):
                pass
            try:
                result['memory_events'] = {
                    key: int(value)
                    for key, value in (line.split() for line in
                                       (group / 'memory.events').read_text(encoding='ascii').splitlines())
                }
            except (OSError, ValueError):
                pass
        save(result)
    return 0 if result['phase'] == 'complete' and not result.get('close_failed') else 1


if __name__ == '__main__':
    raise SystemExit(main())
