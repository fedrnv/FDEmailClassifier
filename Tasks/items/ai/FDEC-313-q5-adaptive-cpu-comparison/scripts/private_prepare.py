#!/usr/bin/env python3
"""Prepare private comparison inputs; never print identities or message text."""
import errno
import hashlib
import json
import os
import socket
import stat
import sys
from pathlib import Path
import guard_tools
import protected_inputs
import stage_gate

ROOT = Path('/root/fdec313-q5-adaptive-v2-20261207')
DESTINATION = ROOT / 'private-prepared-v1'
TECH_GUARD = Path('/root/fdec311-worker-recheck-20261206/technical-guard.txt')
TECH_GUARD_SHA = 'caef1ebcdff5dd7c8415ddf3869cac610face49e766b50df0bc3bc7b9372adb7'
UNIT = 'fdec313-private-prepare-v1'
LAUNCH_QUALIFIED = True


def private_directory(path):
    info = path.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0
            or stat.S_IMODE(info.st_mode) != 0o700 or path.resolve(strict=True) != path):
        raise RuntimeError('invalid private directory')


def limits_ok(memory, swap, cpu, pids):
    try:
        quota, period = map(int, cpu.split())
        return (int(memory) == 9 * 1024**3 and int(swap) == 0
                and quota > 0 and period > 0 and quota <= period * 2
                and 0 < int(pids) <= 128)
    except (TypeError, ValueError):
        return False


def reject_new_sockets(families, kinds, create):
    for family in families:
        for kind in kinds:
            try:
                trial = create(family, kind)
            except OSError as error:
                if error.errno in (errno.EPERM, errno.EACCES, errno.EAFNOSUPPORT):
                    continue
                raise
            trial.close()
            raise RuntimeError('network socket available')


def reject_inherited_sockets(fds):
    for fd in fds:
        try:
            if stat.S_ISSOCK(fd.stat().st_mode):
                raise RuntimeError('inherited socket')
        except FileNotFoundError:
            pass


def check_isolation(unit=UNIT):
    import resource
    line = Path('/proc/self/cgroup').read_text(encoding='ascii').strip()
    if line != '0::/system.slice/' + unit + '.service':
        raise RuntimeError('unexpected isolation unit')
    group = Path('/sys/fs/cgroup') / line[4:]
    if not limits_ok((group / 'memory.max').read_text(), (group / 'memory.swap.max').read_text(),
                     (group / 'cpu.max').read_text(), (group / 'pids.max').read_text()):
        raise RuntimeError('isolation limits differ')
    if resource.getrlimit(resource.RLIMIT_CORE) != (0, 0):
        raise RuntimeError('core dumps are enabled')
    if os.stat('/proc/self/ns/net').st_ino == os.stat('/proc/1/ns/net').st_ino:
        raise RuntimeError('network namespace is not private')
    families = tuple(getattr(socket, name) for name in
                     ('AF_INET', 'AF_INET6', 'AF_UNIX', 'AF_NETLINK', 'AF_PACKET', 'AF_VSOCK', 'AF_BLUETOOTH')
                     if hasattr(socket, name))
    reject_new_sockets(families, (socket.SOCK_STREAM, socket.SOCK_DGRAM, socket.SOCK_RAW,
                                  socket.SOCK_SEQPACKET), socket.socket)
    reject_inherited_sockets(Path('/proc/self/fd').iterdir())


def save(path, data):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())


def sync_directory(path):
    directory = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def expected_guard():
    selected_guard = protected_inputs.read_private(protected_inputs.Q5 / 'guard-list.txt')
    manifest = json.loads(protected_inputs.read_private(protected_inputs.Q5 / 'selected' / 'manifest.bin'))
    metadata = json.loads(protected_inputs.read_private(protected_inputs.Q5 / 'selected' / 'metadata.json'))
    technical_guard = protected_inputs.read_private(TECH_GUARD)
    if hashlib.sha256(technical_guard).hexdigest() != TECH_GUARD_SHA:
        raise RuntimeError('technical guard identity mismatch')
    return guard_tools.build_guard(selected_guard, manifest, metadata, technical_guard)


def main(nonce, manifest):
    os.umask(0o077)
    if os.geteuid() != 0:
        raise RuntimeError('private preparation requires root')
    if not LAUNCH_QUALIFIED:
        raise RuntimeError('private preparation launcher is not qualified')
    private_directory(Path('/root'))
    private_directory(ROOT)
    check_isolation()
    gate = protected_inputs.read_private(ROOT / (UNIT + '-gate.json'))
    stage_gate.validate(gate, UNIT, os.getpid(), nonce, manifest)
    state = protected_inputs.verify()
    guard = expected_guard()
    corpus = protected_inputs.read_private(protected_inputs.ADAPTIVE / 'corpus.json')
    if hashlib.sha256(corpus).hexdigest() != state['corpus_sha256']:
        raise RuntimeError('invented corpus changed')
    DESTINATION.mkdir(mode=0o700, exist_ok=False)
    private_directory(DESTINATION)
    save(DESTINATION / 'guard-list.txt', guard)
    save(DESTINATION / 'corpus.json', corpus)
    if (protected_inputs.read_private(DESTINATION / 'guard-list.txt') != guard
            or protected_inputs.read_private(DESTINATION / 'corpus.json') != corpus):
        raise RuntimeError('private copies differ')
    if protected_inputs.verify() != state:
        raise RuntimeError('private inputs changed during preparation')
    if (protected_inputs.read_private(DESTINATION / 'guard-list.txt') != guard
            or protected_inputs.read_private(DESTINATION / 'corpus.json') != corpus):
        raise RuntimeError('private copies changed')
    proof = {'schema': 'fdec313-private-preparation/v1', 'phase': 'complete',
             'inputs': state, 'guard_sha256': hashlib.sha256(guard).hexdigest(),
             'corpus_sha256': hashlib.sha256(corpus).hexdigest()}
    save(DESTINATION / 'preparation.json', json.dumps(proof, sort_keys=True, separators=(',', ':')).encode('ascii'))
    sync_directory(DESTINATION)
    print('Private test inputs prepared; details remain protected.')


def run_sanitized(action):
    try:
        action()
    except BaseException:
        print('Private preparation failed.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(run_sanitized(lambda: main(None, None)))
