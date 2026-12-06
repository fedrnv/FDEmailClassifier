#!/usr/bin/env python3
"""Capture a nonfinal incomplete-case snapshot; never infer controller termination."""
import hashlib
import json
import os
import stat
import sys
import types
from pathlib import Path

ROOT = Path('/root/fdec287-shared-quantized-20261206')
CONTROLLER_SHA = 'c8b202265665486a2c691ce6884723a21f2ba863196dbfbf80b6107ba0037d0e'


def load_controller():
    for path in (Path('/root'),ROOT):
        info = path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700 or path.resolve(strict=True) != path:
            raise RuntimeError('invalid private root')
    path = ROOT/'controller.py'
    fd = os.open(path,os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as source:
        info = os.fstat(source.fileno()); data = source.read(1024*1024+1)
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077 or len(data) != info.st_size or hashlib.sha256(data).hexdigest() != CONTROLLER_SHA:
        raise RuntimeError('controller identity mismatch')
    module = types.ModuleType('fdec287_controller'); module.__file__ = str(path)
    exec(compile(data,str(path),'exec'),module.__dict__)
    return module


def main():
    os.umask(0o077)
    if os.geteuid() != 0 or sys.argv[1:]: raise RuntimeError('invalid partial-status invocation')
    control = load_controller()
    state_path = ROOT/'matrix-v1.json'; control.checked(state_path,private=True)
    state_bytes = state_path.read_bytes()
    state_sha = hashlib.sha256(state_bytes).hexdigest()
    matrix = json.loads(state_bytes)
    if matrix.get('phase') == 'complete': raise RuntimeError('complete matrix is not partial')
    if matrix.get('controller_sha256') != CONTROLLER_SHA: raise RuntimeError('wrong controller')
    cases = matrix.get('cases')
    if not isinstance(cases,list) or [c.get('mode') for c in cases] != list(control.MODES[:len(cases)]):
        raise RuntimeError('invalid case sequence')
    result = {'phase':'nonfinal_snapshot','matrix_phase':matrix.get('phase'),'matrix_sha256':state_sha,
              'controller_outcome':'unknown_must_be_reconciled_externally','cases':[],
              'not_listed_at_snapshot':list(control.MODES[len(cases):])}
    for entry in cases:
        name = entry['mode']; unit = 'fdec287-case-v1-'+name
        if entry.get('unit') != unit: raise RuntimeError('invalid case unit')
        status = control.show(unit)
        if status['ActiveState'] in ('activating','deactivating') or status['SubState'] in ('running','start','stop'):
            raise RuntimeError('case unit is still running')
        evidence = {}
        for suffix in ('.json','.bin','.stderr','-unit.stderr','-terminal.json'):
            path = ROOT/(name+suffix)
            if os.path.lexists(path):
                info = path.lstat()
                if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077:
                    raise RuntimeError('invalid partial artifact')
                evidence[suffix] = {'size':info.st_size,'sha256':control.sha(path)}
        result['cases'].append({'mode':name,'controller_phase':entry.get('phase'),'unit_status':status,
                                'terminal_now':control.terminal(unit,status),'artifacts':evidence})
    if control.sha(state_path) != state_sha:
        raise RuntimeError('matrix changed during snapshot')
    for entry in result['cases']:
        if control.show('fdec287-case-v1-'+entry['mode']) != entry['unit_status']:
            raise RuntimeError('unit changed during snapshot')
    control.save(ROOT/'partial-summary-v1.json',result)
    print('Nonfinal private snapshot recorded; controller outcome remains unknown.')


if __name__ == '__main__':
    main()
