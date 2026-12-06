#!/usr/bin/env python3
"""Reject corrupt adapter input using only the random technical fixture."""
import hashlib
import importlib.util
import json
import os
import resource
import subprocess
import sys
from pathlib import Path

ROOT = Path('/root/fdec283-adapter-20261206')
RUNNER_SHA = '683d3cc8437e7f23d1426e1081c44fc0d2bc562084c5ddbd5a1df64d2dbfe780'


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    if os.geteuid() != 0 or sys.version_info[:2] != (3, 13) or os.path.lexists(ROOT/'__pycache__'):
        raise RuntimeError('invalid technical environment')
    runner = ROOT/'run_case.py'
    if sha(runner) != RUNNER_SHA:
        raise RuntimeError('runner identity mismatch')
    spec = importlib.util.spec_from_file_location('run_case', runner)
    case = importlib.util.module_from_spec(spec); spec.loader.exec_module(case)
    case.isolation()
    for path in (Path('/root'), ROOT, ROOT/'technical-adapters-v2'):
        case.private(path, directory=True)
    for path in (ROOT/'technical-adapters-v2.json', ROOT/'technical-adapters-v2/adapter-833.gguf',
                 ROOT/'shared-base-probe-v3', ROOT/'probe-build-v3.json'):
        case.private(path)
    model = Path('/root/fdec-linux-build-20261204/random-qwen.gguf')
    model_hash = '734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6'
    if sha(model) != model_hash:
        raise RuntimeError('random fixture changed')
    metadata = json.loads((ROOT/'technical-adapters-v2.json').read_bytes())
    good = ROOT/'technical-adapters-v2/adapter-833.gguf'; entry = metadata['adapters']['833']
    if metadata.get('phase') != 'complete' or metadata.get('model_sha256') != model_hash or sha(good) != entry['sha256'] or good.stat().st_size != entry['size']:
        raise RuntimeError('technical adapter changed')
    probe = ROOT/'shared-base-probe-v3'; proof = json.loads((ROOT/'probe-build-v3.json').read_bytes())
    if proof.get('phase') != 'complete' or sha(probe) != proof['binary_sha256']:
        raise RuntimeError('probe changed')
    target = ROOT/'negative-adapter.json'
    if target.exists():
        raise RuntimeError('negative case already attempted')
    counts = []
    for bad_position in (None, 0, 1):
        fds = []
        try:
            fds.append(case.seal_model(model, model_hash, model.stat().st_size))
            valid = case.seal_model(good, entry['sha256'], entry['size']); fds.append(valid)
            invalid = case.seal_bytes(b'not a GGUF adapter', 'invalid-adapter'); fds.append(invalid)
            corpus = case.seal_bytes(b'x', 'invalid-test-corpus'); fds.append(corpus)
            system = case.seal_bytes(b'x', 'invalid-test-system'); fds.append(system)
            output = case.make_memfd('invalid-test-output'); fds.append(output)
            adapters = ((valid, valid) if bad_position is None else
                        (invalid, valid) if bad_position == 0 else (valid, invalid))
            argv = [str(probe), 'shared', f'/proc/self/fd/{fds[0]}']
            argv += [f'/proc/self/fd/{fd}' for fd in adapters]
            argv += [str(corpus), str(system), str(output)]
            completed = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                       stderr=subprocess.DEVNULL, pass_fds=tuple(fds), timeout=120, check=False)
            expected = 6 if bad_position is None else 4
            if completed.returncode != expected or os.fstat(output).st_size != 0:
                raise RuntimeError('invalid adapter was not rejected')
            if bad_position is not None:
                counts.append(bad_position)
        finally:
            for fd in fds:
                os.close(fd)
    if sha(model) != model_hash or sha(good) != entry['sha256'] or sha(probe) != proof['binary_sha256']:
        raise RuntimeError('technical inputs changed')
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as f:
        json.dump({'phase': 'complete', 'invalid_positions_rejected': len(counts), 'real_mail': False}, f)
    print('Both corrupt technical adapter positions were rejected.')


if __name__ == '__main__':
    main()
