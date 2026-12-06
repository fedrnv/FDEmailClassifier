#!/usr/bin/env python3
"""Strengthen unstarted comparison runners' transient-unit reconciliation."""
import hashlib
import os
import stat
import subprocess
from pathlib import Path
BASE=Path('/root/fdec282-microbatch-20261205')
UNIT_SHA='9511bf00db19da4a1095f5de9b83cd93f908ea20609fa9fae84cebe329f456bc'
IMPORT='from full_case import PRIVATE, WRAPPER_SHA, initial_save, save, secure_output_directory, secure_runtime_package, sha, normalized_sha\n'
OLD="""        active=subprocess.run(['/usr/bin/systemctl','is-active','--quiet',unit],stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=False)
        if active.returncode not in (3,4):
"""
NEW='        if not terminal(unit):\n'
def write(path,data):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f: f.write(data)
def main():
    os.umask(0o077)
    if os.geteuid()!=0: raise RuntimeError('private root required')
    for path in (Path('/root'),BASE):
        m=path.lstat()
        if not stat.S_ISDIR(m.st_mode) or m.st_uid!=0 or stat.S_IMODE(m.st_mode)!=0o700 or path.resolve(strict=True)!=path:
            raise RuntimeError('invalid private root')
    subprocess.run(['/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8','/usr/bin/python3','-I','-B',
                    str(BASE/'verify_harness.py'),'--pre-upgrade'],stdin=subprocess.DEVNULL,check=True)
    helper=(BASE/'unit_state.py').read_bytes().replace(b'\r\n',b'\n')
    if hashlib.sha256(helper).hexdigest()!=UNIT_SHA: raise RuntimeError('unit-state source mismatch')
    for mode in ('short-small','long-baseline','long-small'):
        root=BASE/('compare-'+mode)
        if any((root/'cases').iterdir()) or os.path.lexists(root/'matrix-summary.json'):
            raise RuntimeError('comparison already started')
        path=root/'run_cases.py'; original=path.read_bytes(); text=original.decode('utf-8')
        if text.count(IMPORT)!=1 or text.count(OLD)!=1: raise RuntimeError('unexpected runner')
        text=text.replace(IMPORT,IMPORT+'from unit_state import terminal\n').replace(OLD,NEW)
        write(root/'run_cases-before-upgrade.py',original)
        write(root/'unit_state.py',helper)
        tmp=root/'run_cases.upgrade'; write(tmp,text.encode('utf-8')); os.replace(tmp,path)
    print('Upgraded unstarted comparison runners to require empty cgroups.')
if __name__=='__main__': main()
