#!/usr/bin/env python3
"""Reconstruct and verify the exact private comparison harness source."""
import hashlib
import os
import stat
import sys
from pathlib import Path
BASE=Path('/root/fdec282-microbatch-20261205')
OLD=Path('/root/fdec280-full-v4-20261205')
OLD_PRIVATE=Path('/root/fdec279-private-v3-20261205')
SOURCES={
 'full_case.py':'899a3e1ddc56c8495f5b6775b4246aced9e6787672f2e9eaa985a1355d8c1163',
 'preflight.py':'0c9b76fb093e9c901fc0cc28f50a13f49f7eb3d62b88446d8b9bc110aefd1781',
 'run_preflight.py':'1dcb91b9b185209afcedcd73e9369b0ce4a60aee2aa08a93c31bb5ac53434ba6',
 'run_cases.py':'a9b72dbe8924b486a569ac4cafba33e596265b46cd4a9a1828f01ab20d2e2d24',
 'verify_inputs.py':'b2b8669b7dd1695d64f599ad572eb9885f8d195bf2c1b7d4f2fa84bed74b9706',
}
UNIT_SHA='9511bf00db19da4a1095f5de9b83cd93f908ea20609fa9fae84cebe329f456bc'
IMPORT='from full_case import PRIVATE, WRAPPER_SHA, initial_save, save, secure_output_directory, secure_runtime_package, sha, normalized_sha\n'
OLD_STATE="""        active=subprocess.run(['/usr/bin/systemctl','is-active','--quiet',unit],stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=False)
        if active.returncode not in (3,4):
"""
def substitute(text,old,new):
    if text.count(old)!=1: raise RuntimeError('unexpected upstream harness')
    return text.replace(old,new)
def directory(path):
    m=path.lstat()
    if not stat.S_ISDIR(m.st_mode) or m.st_uid!=0 or stat.S_IMODE(m.st_mode)!=0o700 or path.resolve(strict=True)!=path:
        raise RuntimeError('invalid private directory')
def main():
    if os.geteuid()!=0: raise RuntimeError('private root required')
    if sys.argv[1:] not in ([],['--pre-upgrade']): raise RuntimeError('invalid invocation')
    pre=sys.argv[1:]==['--pre-upgrade']
    for path in (Path('/root'),BASE,OLD): directory(path)
    base_helper=BASE/'unit_state.py'; m=base_helper.lstat()
    if not stat.S_ISREG(m.st_mode) or m.st_uid!=0 or stat.S_IMODE(m.st_mode)&0o022 or hashlib.sha256(base_helper.read_bytes().replace(b'\r\n',b'\n')).hexdigest()!=UNIT_SHA:
        raise RuntimeError('base unit-state helper mismatch')
    for mode in ('short-small','long-baseline','long-small'):
        root=BASE/('compare-'+mode); directory(root); directory(root/'cases')
        if os.path.lexists(root/'__pycache__'): raise RuntimeError('unexpected harness bytecode')
        if not pre:
            helper=root/'unit_state.py'; m=helper.lstat()
            if not stat.S_ISREG(m.st_mode) or m.st_uid!=0 or stat.S_IMODE(m.st_mode)&0o077 or hashlib.sha256(helper.read_bytes()).hexdigest()!=UNIT_SHA:
                raise RuntimeError('unit-state helper mismatch')
        for name,digest in SOURCES.items():
            data=(OLD/name).read_bytes().replace(b'\r\n',b'\n')
            if hashlib.sha256(data).hexdigest()!=digest: raise RuntimeError('baseline harness changed')
            text=substitute(data.decode('utf-8'),"ROOT=Path('/root/fdec280-full-v4-20261205')",f"ROOT=Path('{root}')")
            if name=='full_case.py':
                private=OLD_PRIVATE if mode=='long-baseline' else BASE/'runtime-small'
                text=substitute(text,"PRIVATE=Path('/root/fdec279-private-v3-20261205')",f"PRIVATE=Path('{private}')")
                text=substitute(text,'0::/system.slice/fdec280-case-','0::/system.slice/fdec282-case-')
            if name=='run_preflight.py': text=substitute(text,'--unit=fdec280-case-v4c-preflight-',f'--unit=fdec282-case-{mode}-preflight-')
            if name=='run_cases.py': text=substitute(text,"unit='fdec280-case-v4-'+fmt",f"unit='fdec282-case-{mode}-'+fmt")
            if mode!='short-small':
                if name in ('full_case.py','verify_inputs.py'):
                    text=substitute(text,'len(rows)!=24','len(rows)!=1')
                    text=substitute(text,'list(range(24))','list(range(1))')
                    prior=("any(sum(r.get('group')==group_name for r in rows)!=8 for group_name in ('phishing','spam','ordinary'))"
                           if name=='full_case.py' else "any(sum(r['group']==name for r in rows)!=8 for name in ('phishing','spam','ordinary'))")
                    text=substitute(text,prior,"rows[0].get('group')!='ordinary'")
                if name=='run_cases.py': text=substitute(text,'len(observations)!=24 or valid!=24','len(observations)!=1 or valid!=1')
            if name=='run_cases.py' and not pre:
                backup=root/'run_cases-before-upgrade.py'; m=backup.lstat()
                if not stat.S_ISREG(m.st_mode) or m.st_uid!=0 or stat.S_IMODE(m.st_mode)&0o077 or backup.read_bytes()!=text.encode('utf-8'):
                    raise RuntimeError('original runner mismatch')
                text=substitute(text,IMPORT,IMPORT+'from unit_state import terminal\n')
                text=substitute(text,OLD_STATE,'        if not terminal(unit):\n')
            actual=root/name; m=actual.lstat()
            if not stat.S_ISREG(m.st_mode) or m.st_uid!=0 or stat.S_IMODE(m.st_mode)&0o077 or actual.read_bytes()!=text.encode('utf-8'):
                raise RuntimeError('comparison harness mismatch')
    print('Private comparison harnesses match their pinned source and transformations.')
if __name__=='__main__': main()
