#!/usr/bin/env python3
"""Check that an unexpected Cargo configuration fails the private verifier."""
import os
import stat
import subprocess
from pathlib import Path

ROOT=Path('/root/fdec291-private-q8-guard-20261206')
SOURCE=ROOT/'source'
CONFIG_DIR=SOURCE/'.cargo'
CONFIG=CONFIG_DIR/'config.toml'
VERIFY=SOURCE/'Tasks/items/ai/FDEC-291-private-q8-shared-guard-check/scripts/verify_private.py'
PYTHON='/root/fdec267-quantization-20261205/venv/bin/python'

def main():
    os.umask(0o077)
    if os.geteuid()!=0 or SOURCE.resolve(strict=True)!=SOURCE or os.path.lexists(CONFIG_DIR):
        raise RuntimeError('invalid verifier negative-test workspace')
    CONFIG_DIR.mkdir(mode=0o700)
    directory=CONFIG_DIR.lstat()
    fd=os.open(CONFIG,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as file:
        file.write(b'[build]\n');file.flush();os.fsync(file.fileno())
    created=CONFIG.lstat()
    try:
        env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8'}
        run=subprocess.run([PYTHON,'-I','-B',str(VERIFY)],env=env,stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=600)
        if run.returncode==0 or not any(token in run.stderr for token in (b'unexpected source entry',b'unexpected Cargo configuration')):
            raise RuntimeError('unexpected Cargo config was not rejected')
    finally:
        current=CONFIG.lstat(); parent=CONFIG_DIR.lstat()
        if not stat.S_ISREG(current.st_mode) or (current.st_dev,current.st_ino)!=(created.st_dev,created.st_ino) or (parent.st_dev,parent.st_ino)!=(directory.st_dev,directory.st_ino):
            raise RuntimeError('negative-test path changed; preserve it')
        CONFIG.unlink()
        CONFIG_DIR.rmdir()
    run=subprocess.run([PYTHON,'-I','-B',str(VERIFY)],env=env,stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=600)
    if run.returncode!=0: raise RuntimeError('verifier did not pass after removing the owned test config')
    print('PASS: unexpected Cargo config rejected; original private source then reverified.')

if __name__=='__main__':
    main()
