#!/usr/bin/env python3
"""Synthetic negative tests for the standalone diagnostic's identity boundary."""
import hashlib
import os
from pathlib import Path
import run_encoder


def main():
    os.umask(0o077)
    path = Path('/root/fdec273-security-v2-20261205/synthetic-sealing-input')
    with path.open('xb') as out:
        out.write(b'not a model')
    size = path.stat().st_size
    good = hashlib.sha256(path.read_bytes()).hexdigest()
    before = len(list(Path('/proc/self/fd').iterdir()))
    for digest, length in [('0' * 64, size), (good, size + 1), (good, size - 1)]:
        try:
            run_encoder.sealed_input(path, digest, length, True)
        except RuntimeError:
            pass
        else:
            raise RuntimeError('invalid input accepted')
        if len(list(Path('/proc/self/fd').iterdir())) != before:
            raise RuntimeError('descriptor leaked after failure')
    fd = run_encoder.sealed_input(path, good, size, True)
    try:
        path.write_bytes(b'changed source')
        os.lseek(fd, 0, os.SEEK_SET)
        if os.read(fd, size) != b'not a model':
            raise RuntimeError('sealed copy changed with source')
        for action in (lambda: os.write(fd, b'x'), lambda: os.ftruncate(fd, 1)):
            try:
                action()
            except PermissionError:
                pass
            else:
                raise RuntimeError('sealed copy was mutable')
    finally:
        os.close(fd)
    if len(list(Path('/proc/self/fd').iterdir())) != before:
        raise RuntimeError('descriptor leaked after success')
    corpus = run_encoder.sealed_corpus()
    try:
        for action in (lambda: os.write(corpus, b'x'), lambda: os.ftruncate(corpus, 1)):
            try:
                action()
            except PermissionError:
                pass
            else:
                raise RuntimeError('sealed synthetic corpus was mutable')
    finally:
        os.close(corpus)
    if len(list(Path('/proc/self/fd').iterdir())) != before:
        raise RuntimeError('corpus descriptor leaked')
    print('PASS: synthetic model and corpus sealing, identity and lifetime checks')


if __name__ == '__main__':
    main()
