#!/usr/bin/env python3
"""Recheck retained selected lineage in a bounded, isolated private unit."""
import errno
import hashlib
import os
from pathlib import Path
import socket
import stat
import types

PRIOR = Path('/root/fdec313-q5-adaptive-v2-20261207/protected_inputs.py')
PRIOR_SHA = 'a2cb284524e4935b2572cf291e6d3e45217e993c9baba436f444377eb62853e9'
UNIT = 'fdec315-lineage-v3'


def limits_ok(memory, swap, cpu, pids):
    try:
        quota, period = map(int, cpu.split())
        return (0 < int(memory) <= 9 * 1024**3 and int(swap) == 0
                and quota > 0 and period > 0 and quota <= period * 2 and 0 < int(pids) <= 128)
    except (TypeError, ValueError):
        return False


def check_isolation():
    import resource
    if os.geteuid() != 0 or Path('/proc/self/cgroup').read_text().strip() != '0::/system.slice/' + UNIT + '.service':
        raise RuntimeError('invalid private unit')
    group = Path('/sys/fs/cgroup/system.slice') / (UNIT + '.service')
    if not limits_ok((group / 'memory.max').read_text(), (group / 'memory.swap.max').read_text(),
                     (group / 'cpu.max').read_text(), (group / 'pids.max').read_text()):
        raise RuntimeError('resource limits differ')
    if resource.getrlimit(resource.RLIMIT_CORE) != (0, 0):
        raise RuntimeError('core dumps are enabled')
    if os.stat('/proc/self/ns/net').st_ino == os.stat('/proc/1/ns/net').st_ino:
        raise RuntimeError('network isolation is absent')
    for name in ('AF_INET', 'AF_INET6', 'AF_UNIX', 'AF_NETLINK', 'AF_PACKET', 'AF_VSOCK'):
        if not hasattr(socket, name):
            continue
        for kind in (socket.SOCK_STREAM, socket.SOCK_DGRAM):
            try:
                trial = socket.socket(getattr(socket, name), kind)
            except OSError as error:
                if error.errno in (errno.EPERM, errno.EACCES, errno.EAFNOSUPPORT):
                    continue
                raise
            trial.close()
            raise RuntimeError('unexpected network socket')
    for fd in Path('/proc/self/fd').iterdir():
        try:
            if stat.S_ISSOCK(fd.stat().st_mode):
                raise RuntimeError('inherited socket')
        except FileNotFoundError:
            pass


def load_prior():
    info = PRIOR.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) & 0o077 or PRIOR.resolve(strict=True) != PRIOR):
        raise RuntimeError('invalid prior verifier')
    fd = os.open(PRIOR, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as stream:
        source = stream.read(1024 * 1024 + 1)
    if len(source) > 1024 * 1024 or hashlib.sha256(source).hexdigest() != PRIOR_SHA:
        raise RuntimeError('prior verifier differs')
    module = types.ModuleType('fdec315_prior_verifier')
    module.__file__ = str(PRIOR)
    exec(compile(source, str(PRIOR), 'exec'), module.__dict__)
    return module


def main():
    check_isolation()
    module = load_prior()
    first = module.verify()
    if module.verify() != first:
        raise RuntimeError('selected inputs changed')
    print('Retained selected lineage and invented corpus verified twice.')


if __name__ == '__main__':
    main()
