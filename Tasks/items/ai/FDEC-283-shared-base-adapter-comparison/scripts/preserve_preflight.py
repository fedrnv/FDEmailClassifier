#!/usr/bin/env python3
"""Preserve the known stopped first preflight before using a changed runner."""
import json
import hashlib
import importlib.util
import os
import stat
import sys
from pathlib import Path

ROOT = Path('/root/fdec283-adapter-20261206')
FILES = ('matrix.json', 'technical-unit.stderr', 'technical-controller.stderr')


def main():
    os.umask(0o077)
    if os.geteuid() != 0 or len(sys.argv) != 1:
        raise RuntimeError('private root required')
    root = ROOT.lstat()
    if not stat.S_ISDIR(root.st_mode) or root.st_uid != 0 or stat.S_IMODE(root.st_mode) != 0o700 or ROOT.resolve(strict=True) != ROOT:
        raise RuntimeError('invalid private workspace')
    helper = ROOT/'unit_state.py'
    if os.path.lexists(ROOT/'__pycache__') or hashlib.sha256(helper.read_bytes()).hexdigest() != '8b902d14a528c773a203085b3143500f0e19638bca9073265676a910e2e93756':
        raise RuntimeError('unit-state helper unavailable')
    spec = importlib.util.spec_from_file_location('unit_state', helper)
    state = importlib.util.module_from_spec(spec); spec.loader.exec_module(state)
    if not state.terminal('fdec283-case-technical'):
        raise RuntimeError('prior unit is not terminal')
    record = json.loads((ROOT/'matrix.json').read_bytes())
    cases = record.get('cases')
    if record.get('phase') != 'stopped' or not isinstance(cases, list) or len(cases) != 1 or cases[0].get('mode') != 'technical' or cases[0].get('phase') != 'failed_or_partial' or cases[0].get('exit_code') != 1:
        raise RuntimeError('unexpected preflight state')
    if any(os.path.lexists(ROOT/('technical'+suffix)) for suffix in ('.json', '.bin', '.stderr')):
        raise RuntimeError('unexpected partial case data')
    sources = []
    for name in FILES:
        path = ROOT/name; info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o022:
            raise RuntimeError('invalid prior record')
        sources.append((path, info.st_dev, info.st_ino))
    destination = ROOT/'preflight-attempt-v1'
    destination.mkdir(mode=0o700)
    for source, device, inode in sources:
        current = source.lstat()
        if (current.st_dev, current.st_ino) != (device, inode) or not stat.S_ISREG(current.st_mode):
            raise RuntimeError('prior record changed')
        os.link(source, destination/source.name, follow_symlinks=False)
    for source, device, inode in sources:
        current = source.lstat()
        if (current.st_dev, current.st_ino) != (device, inode) or not stat.S_ISREG(current.st_mode):
            raise RuntimeError('prior record changed during preservation')
        source.unlink()
    print('Preserved the stopped preflight records in the private task workspace.')


if __name__ == '__main__':
    main()
