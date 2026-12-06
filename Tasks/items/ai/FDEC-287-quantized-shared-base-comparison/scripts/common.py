#!/usr/bin/env python3
"""Private CPU diagnostic primitives; never print protected data."""
import errno
import hashlib
import os
import socket
import stat
import types
from pathlib import Path

ROOT = Path('/root/fdec287-shared-quantized-20261206')
LEGACY = Path('/root/fdec283-adapter-20261206')
MAX_BYTES = 9 * 1024**3


def sha(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def private(path, directory=False):
    info = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    if not kind(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077:
        raise RuntimeError('invalid private object')
    if path.resolve(strict=True) != path:
        raise RuntimeError('unexpected path resolution')
    return info


def isolation(unit):
    line = Path('/proc/self/cgroup').read_text(encoding='ascii').strip()
    if line != '0::/system.slice/' + unit + '.service':
        raise RuntimeError('unexpected cgroup')
    group = Path('/sys/fs/cgroup') / line[4:]
    if int((group/'memory.max').read_text()) != MAX_BYTES or int((group/'memory.swap.max').read_text()) != 0:
        raise RuntimeError('memory limits missing')
    quota, period = map(int, (group/'cpu.max').read_text().split())
    if quota > period * 2 or int((group/'pids.max').read_text()) > 128:
        raise RuntimeError('CPU limits missing')
    if os.stat('/proc/self/ns/net').st_ino == os.stat('/proc/1/ns/net').st_ino:
        raise RuntimeError('network not private')
    for family in (socket.AF_INET, socket.AF_INET6, socket.AF_UNIX, socket.AF_NETLINK, socket.AF_PACKET):
        for kind in (socket.SOCK_STREAM, socket.SOCK_DGRAM):
            try:
                trial = socket.socket(family, kind)
            except OSError as exc:
                if exc.errno in (errno.EPERM, errno.EACCES, errno.EAFNOSUPPORT):
                    continue
                raise
            trial.close()
            raise RuntimeError('network socket available')
    for fd in Path('/proc/self/fd').iterdir():
        try:
            if stat.S_ISSOCK(fd.stat().st_mode):
                raise RuntimeError('inherited socket')
        except FileNotFoundError:
            pass
    return group


def module(name, path, digest):
    if path.resolve(strict=True) != path:
        raise RuntimeError('unexpected helper path')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o022 or info.st_size > 1024 * 1024:
            raise RuntimeError('invalid checked helper')
        data = source.read(1024 * 1024 + 1)
    if len(data) != info.st_size or hashlib.sha256(data).hexdigest() != digest:
        raise RuntimeError('checked helper changed')
    loaded = types.ModuleType(name)
    loaded.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), loaded.__dict__)
    return loaded


def save(path, data):
    import json
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as out:
        json.dump(data, out, sort_keys=True, separators=(',', ':'))
        out.flush()
        os.fsync(out.fileno())
