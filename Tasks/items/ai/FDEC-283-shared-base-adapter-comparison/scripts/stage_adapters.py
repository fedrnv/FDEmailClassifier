#!/usr/bin/env python3
"""Stream only the manifest-bound adapter files into the private VPS workspace."""
import base64
import hashlib
import json
import os
import stat
import subprocess
import sys
import tempfile
import threading
import zipfile
from pathlib import Path

MANIFEST_SHA = 'c5c9711c7c0e2fb8155ca8337cccf50c16de0e2300179540e1af407c8f024689'
ROLES = {
    '833': 'providers/833_step650/adapter-f16.gguf',
    '1234': 'providers/1234_step960/adapter-f16.gguf',
}
ROOT = Path('/root/fdec283-adapter-20261206')
REMOTE_MANIFEST = Path('/root/fdec265-full-smoke-20261205/manifest.bin')
HOST_FINGERPRINT = 'PScBw3sSiev5KFt0Y6qDx9JRt0tNIfQzz0M+n9dUcDM'


def known_hosts_checked(path):
    entries = [line.split() for line in path.read_text(encoding='ascii').splitlines() if line.strip()]
    if len(entries) != 2 or {row[0] for row in entries if len(row) == 3} != {'45.144.214.22', '87.106.11.14'}:
        raise RuntimeError('unexpected known-hosts inventory')
    target = next(row for row in entries if row[0] == '87.106.11.14')
    if target[1] != 'ssh-ed25519':
        raise RuntimeError('unexpected host key algorithm')
    fingerprint = base64.b64encode(hashlib.sha256(base64.b64decode(target[2], validate=True)).digest()).decode('ascii').rstrip('=')
    if fingerprint != HOST_FINGERPRINT:
        raise RuntimeError('VPS fingerprint changed')


def manifest(raw):
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA:
        raise RuntimeError('authenticated manifest mismatch')
    parsed = json.loads(raw)
    records = {}
    for role, name in ROLES.items():
        matches = [row for row in parsed['files'] if row['path'] == name]
        if len(matches) != 1 or matches[0]['size'] != 20212000:
            raise RuntimeError('missing or ambiguous adapter')
        digest = matches[0]['sha256']
        if len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
            raise RuntimeError('invalid adapter digest')
        records[role] = (name, matches[0]['size'], digest)
    return records


def receive(role):
    if os.geteuid() != 0 or role not in ROLES:
        raise RuntimeError('unexpected receiver')
    root = ROOT.lstat()
    m = REMOTE_MANIFEST.lstat()
    if not stat.S_ISDIR(root.st_mode) or root.st_uid != 0 or stat.S_IMODE(root.st_mode) != 0o700:
        raise RuntimeError('invalid destination directory')
    if not stat.S_ISREG(m.st_mode) or m.st_uid != 0 or stat.S_IMODE(m.st_mode) & 0o077:
        raise RuntimeError('invalid private manifest')
    _, length, expected = manifest(REMOTE_MANIFEST.read_bytes())[role]
    os.umask(0o077)
    path = ROOT / ('adapter-' + role + '.gguf')
    fd, temporary_name = tempfile.mkstemp(prefix='incoming-' + role + '-', dir=ROOT)
    temporary = Path(temporary_name)
    identity = os.fstat(fd)
    try:
        digest = hashlib.sha256()
        total = 0
        with os.fdopen(fd, 'wb') as target:
            while True:
                block = sys.stdin.buffer.read(1024 * 1024)
                if not block:
                    break
                total += len(block)
                if total > length:
                    raise RuntimeError('adapter exceeds signed size')
                digest.update(block)
                target.write(block)
            target.flush()
            os.fsync(target.fileno())
        if total != length or digest.hexdigest() != expected:
            raise RuntimeError('received adapter identity mismatch')
        current = temporary.lstat()
        if not stat.S_ISREG(current.st_mode) or (current.st_dev, current.st_ino) != (identity.st_dev, identity.st_ino):
            raise RuntimeError('temporary adapter identity changed')
        # A hard link is an atomic no-replace publication on the same filesystem.
        os.link(temporary, path, follow_symlinks=False)
    finally:
        current = temporary.lstat()
        if not stat.S_ISREG(current.st_mode) or (current.st_dev, current.st_ino) != (identity.st_dev, identity.st_ino):
            raise RuntimeError('temporary adapter identity changed during cleanup')
        temporary.unlink()
    directory = os.open(ROOT, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    print('Received and verified one signed adapter.')


def send():
    archive = (Path(os.environ['LOCALAPPDATA']) / 'FDEmailClassifier' /
               'private-FDEC-087-received-20261128' / 'restored' /
               'FDEC-087-evaluated-classifier.zip')
    with zipfile.ZipFile(archive) as source:
        manifest_name = 'evaluated-classifier/manifest.json'
        if sum(item.filename == manifest_name for item in source.infolist()) != 1:
            raise RuntimeError('ambiguous archive manifest')
        records = manifest(source.read(manifest_name))
        for role, (name, length, expected) in records.items():
            member = 'evaluated-classifier/' + name
            matches = [item for item in source.infolist() if item.filename == member]
            if len(matches) != 1 or matches[0].file_size != length:
                raise RuntimeError('invalid archive member')
            # Verify before transferring; stream again while the receiver verifies.
            with source.open(matches[0]) as data:
                if hashlib.file_digest(data, 'sha256').hexdigest() != expected:
                    raise RuntimeError('archive adapter identity mismatch')
            known_hosts = (Path(os.environ['LOCALAPPDATA']) / 'FDEmailClassifier' /
                           'private-FDEC-087-received-20261128' / 'vps-known-hosts')
            known_hosts_checked(known_hosts)
            cmd = ['ssh', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
                   '-o', 'GlobalKnownHostsFile=none', '-o', 'HostKeyAlgorithms=ssh-ed25519',
                   '-o', 'UpdateHostKeys=no', '-o', 'UserKnownHostsFile=' + known_hosts.as_posix(), 'root@87.106.11.14',
                   'python3', '-I', '-B', '/root/fdec283-adapter-20261206/stage_adapters.py', 'receive', role]
            child = subprocess.Popen(cmd, stdin=subprocess.PIPE)
            timed_out = threading.Event()
            def terminate_transfer():
                timed_out.set()
                try:
                    child.kill()
                except ProcessLookupError:
                    pass
            timer = threading.Timer(180, terminate_transfer)
            timer.start()
            try:
                digest = hashlib.sha256()
                with source.open(matches[0]) as data:
                    while block := data.read(1024 * 1024):
                        digest.update(block)
                        child.stdin.write(block)
                child.stdin.close()
                status = child.wait(timeout=120)
                if timed_out.is_set() or status != 0 or digest.hexdigest() != expected:
                    raise RuntimeError('adapter transfer failed')
            except BaseException:
                if child.poll() is None:
                    child.kill()
                    child.wait()
                raise
            finally:
                timer.cancel()
    print('Both selected adapters staged without an intermediate Windows copy.')


if __name__ == '__main__':
    if sys.argv[1:] == ['send']:
        send()
    elif len(sys.argv) == 3 and sys.argv[1] == 'receive':
        receive(sys.argv[2])
    else:
        raise SystemExit('invalid invocation')
