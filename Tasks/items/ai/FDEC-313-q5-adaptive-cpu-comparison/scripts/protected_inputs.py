#!/usr/bin/env python3
"""Revalidate prior private evidence without emitting protected identities."""
import hashlib
import json
import os
import stat
import types
from pathlib import Path

Q5 = Path('/root/fdec295-q5-worker-20261206')
ADAPTIVE = Path('/root/fdec302-selected-adaptive-20261206')
Q5_PREPARE_SHA = '32930633aba26333870b1bfc0f6f04cce8cf1f40c07a4a06655a5ef8d8e3b06f'
ADAPTIVE_CODE_SHA = 'ada68c6841d5b9e3143145fb8ba0930bbaa3ef0bb49be18e5cc8759d60c9b82e'


def read_private(path):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) & 0o077 or path.resolve(strict=True) != path):
        raise RuntimeError('invalid private input')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        opened = os.fstat(file.fileno())
        if (opened.st_dev, opened.st_ino, opened.st_size, opened.st_nlink) != (info.st_dev, info.st_ino, info.st_size, 1):
            raise RuntimeError('private input changed before read')
        data = file.read()
        after = os.fstat(file.fileno())
        if (after.st_dev, after.st_ino, after.st_size, after.st_nlink) != (opened.st_dev, opened.st_ino, opened.st_size, 1):
            raise RuntimeError('private input changed during read')
    return data


def load_checked(path, expected, name):
    data = read_private(path)
    if hashlib.sha256(data).hexdigest() != expected:
        raise RuntimeError('prior verifier identity mismatch')
    result = types.ModuleType(name)
    result.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), result.__dict__)
    return result


def matching_corpora(q5, adaptive):
    if (q5.get('schema') != 'fdec-artificial-safety-smoke/v1'
            or adaptive.get('schema') != q5.get('schema')
            or q5.get('source') != 'newly_invented'
            or adaptive.get('source') != 'newly_invented'):
        return False
    left, right = q5.get('rows'), adaptive.get('rows')
    return (isinstance(left, list) and isinstance(right, list) and len(left) == 24
            and len(right) == 25 and left == right[:24]
            and [row.get('index') for row in right] == list(range(25)))


def verify():
    """Return private evidence bindings; the caller must keep them protected."""
    if os.geteuid() != 0:
        raise RuntimeError('private verifier requires root')
    old_q5 = load_checked(Q5 / 'prepare_worker.py', Q5_PREPARE_SHA, 'fdec313_q5_prior')
    q5_state = old_q5.verify()
    manifest = read_private(ADAPTIVE / 'code-sha256.json')
    if hashlib.sha256(manifest).hexdigest() != ADAPTIVE_CODE_SHA:
        raise RuntimeError('prior diagnostic manifest mismatch')
    entries = json.loads(manifest)
    if set(entries) != {'prepare.py', 'run.py', 'overlay.py', 'probe.rs', 'aggregate.py'}:
        raise RuntimeError('prior diagnostic inventory mismatch')
    old_adaptive = load_checked(ADAPTIVE / 'prepare.py', entries['prepare.py'], 'fdec313_adaptive_prior')
    previous = os.environ.get('FDEC302_CODE_SHA')
    os.environ['FDEC302_CODE_SHA'] = ADAPTIVE_CODE_SHA
    try:
        adaptive_state = old_adaptive.verify()
    finally:
        if previous is None:
            os.environ.pop('FDEC302_CODE_SHA', None)
        else:
            os.environ['FDEC302_CODE_SHA'] = previous
    q5_corpus = read_private(Q5 / 'corpus.json')
    adaptive_corpus = read_private(ADAPTIVE / 'corpus.json')
    if not matching_corpora(json.loads(q5_corpus), json.loads(adaptive_corpus)):
        raise RuntimeError('invented corpora are not the same paired inputs')
    return {'q5': q5_state, 'adaptive': adaptive_state,
            'corpus_sha256': hashlib.sha256(adaptive_corpus).hexdigest()}
