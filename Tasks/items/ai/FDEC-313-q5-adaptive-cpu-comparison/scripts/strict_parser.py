#!/usr/bin/env python3
"""Load only the previously qualified strict result parser into a private copy."""
import hashlib
import json
import os
import stat
import sys
from pathlib import Path

SOURCE = Path('/root/fdec302-selected-adaptive-20261206/strict-parser/fdemailclassifier')
FILES = {
    '_native.so': '142f60f9cda494ea162a4999709e5f6e97481bee69a62ed024ccb21e3a7f34a9',
    '__init__.py': '051668acdd1adfc14fe1ea0fa9159d7f914fa9a11bbf8f9f7c42fbe061d94b9a',
}


def check_data(data, expected):
    if hashlib.sha256(data).hexdigest() != expected:
        raise RuntimeError('parser source identity mismatch')
    return data


def checked_bytes(path, expected):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0
            or stat.S_IMODE(info.st_mode) & 0o022 or path.resolve(strict=True) != path):
        raise RuntimeError('invalid parser source')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        before = os.fstat(file.fileno())
        if (before.st_dev, before.st_ino, before.st_size) != (info.st_dev, info.st_ino, info.st_size):
            raise RuntimeError('parser source changed')
        data = file.read()
        after = os.fstat(file.fileno())
        if (after.st_dev, after.st_ino, after.st_size) != (before.st_dev, before.st_ino, before.st_size):
            raise RuntimeError('parser source changed during read')
    return check_data(data, expected)


def prepare_and_load(parent):
    """Return the checked parser; the private destination must not exist."""
    if os.geteuid() != 0 or any(name == 'fdemailclassifier' or name.startswith('fdemailclassifier.') for name in sys.modules):
        raise RuntimeError('unexpected parser process state')
    info = parent.parent.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0
            or stat.S_IMODE(info.st_mode) & 0o077 or parent.parent.resolve(strict=True) != parent.parent):
        raise RuntimeError('parser parent is not private')
    parent.mkdir(mode=0o700, exist_ok=False)
    package = parent / 'fdemailclassifier'
    package.mkdir(mode=0o700, exist_ok=False)
    for name, expected in FILES.items():
        data = checked_bytes(SOURCE / name, expected)
        fd = os.open(package / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'wb') as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        if checked_bytes(package / name, expected) != data:
            raise RuntimeError('parser copy mismatch')
    sys.path.insert(0, str(parent))
    import fdemailclassifier as fdec
    if (Path(fdec.__file__).resolve() != package / '__init__.py'
            or Path(fdec._native.__file__).resolve() != package / '_native.so'
            or any(name.startswith('_synthetic_') for name in dir(fdec._native))):
        raise RuntimeError('unexpected parser implementation')
    try:
        fdec.parse_result('{"sample":"synthetic"}')
    except Exception:
        pass
    else:
        raise RuntimeError('strict parser accepted an invalid result')
    sample = ('{"schema_version":"1","status":"classified","topics":["work","finance"],'
              '"priority":"high","security":{"spam":"clear","phishing":"unknown",'
              '"malware":"unknown"},"suggested_action":"review"}')
    if fdec.parse_result(sample) != json.loads(sample):
        raise RuntimeError('strict parser rejected or changed the synthetic valid control')
    return fdec.parse_result
