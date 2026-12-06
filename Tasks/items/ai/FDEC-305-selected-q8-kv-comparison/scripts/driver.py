#!/usr/bin/env python3
"""Invoke the independently pinned private controller on the authorized host."""
import subprocess
import sys

CONTROLLER_SHA256 = '29f0b2c380c3b5081695cea16e7242db0b0ce5bf0dd0be3dbac5818876ff5bad'
MODES = ('prepare','build','technical-baseline','technical','deny','baseline-short','q8-short','baseline-long','q8-long','aggregate')
PYTHON = '/root/fdec267-quantization-20261205/venv/bin/python'
BOOTSTRAP = r'''
import hashlib,os,stat,sys
from pathlib import Path
root=Path('/root/fdec305-selected-q8kv-20261206-v2')
def checked(path,directory=False):
    info=path.lstat(); kind=stat.S_ISDIR if directory else stat.S_ISREG
    if not kind(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077 or path.resolve(strict=True)!=path or (not directory and info.st_nlink!=1):
        raise RuntimeError('invalid controller bootstrap object')
    if directory: return None
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as file:
        before=os.fstat(file.fileno())
        if (before.st_dev,before.st_ino,before.st_nlink,before.st_size)!=(info.st_dev,info.st_ino,1,info.st_size):
            raise RuntimeError('controller bootstrap changed')
        data=file.read(); after=os.fstat(file.fileno())
        if (after.st_dev,after.st_ino,after.st_nlink,after.st_size)!=(before.st_dev,before.st_ino,1,before.st_size):
            raise RuntimeError('controller bootstrap changed while reading')
    return data
checked(Path('/root'),True); checked(root,True)
path=root/'controller.py'; data=checked(path)
if hashlib.sha256(data).hexdigest()!=EXPECTED: raise RuntimeError('controller identity mismatch')
sys.argv=[str(path)]+sys.argv[1:]
exec(compile(data,str(path),'exec'),{'__name__':'__main__','__file__':str(path)})
'''


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ('start','finish') or sys.argv[2] not in MODES:
        raise SystemExit('Usage: driver.py start|finish STAGE')
    if len(CONTROLLER_SHA256) != 64:
        raise SystemExit('Controller identity has not been pinned')
    program = 'EXPECTED='+repr(CONTROLLER_SHA256)+'\n'+BOOTSTRAP
    result = subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=15','root@87.106.11.14',
                             PYTHON,'-I','-B','-',sys.argv[1],sys.argv[2]],
                            input=program.encode(),timeout=60)
    raise SystemExit(result.returncode)


if __name__ == '__main__':
    main()
