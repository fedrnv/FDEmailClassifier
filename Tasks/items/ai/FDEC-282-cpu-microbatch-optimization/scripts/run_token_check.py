#!/usr/bin/env python3
"""Run the private long-input token check in one isolated CPU unit."""
import hashlib
import json
import os
import stat
import subprocess
import sys
from pathlib import Path
BASE=Path('/root/fdec282-microbatch-20261205')
def main():
    os.umask(0o077)
    if os.geteuid()!=0: raise RuntimeError('private root required')
    for path in (Path('/root'),BASE):
        info=path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700 or path.resolve(strict=True)!=path:
            raise RuntimeError('invalid private root')
    if os.path.lexists(BASE/'__pycache__'): raise RuntimeError('unexpected bytecode cache')
    helper=BASE/'unit_state.py'; info=helper.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o022 or hashlib.sha256(helper.read_bytes().replace(b'\r\n',b'\n')).hexdigest()!='9511bf00db19da4a1095f5de9b83cd93f908ea20609fa9fae84cebe329f456bc':
        raise RuntimeError('unit-state helper mismatch')
    sys.path.insert(0,str(BASE)); from unit_state import terminal
    report=BASE/'token-counts.json'; stderr=BASE/'token-check.stderr'
    if os.path.lexists(report) or os.path.lexists(stderr): raise RuntimeError('token check already attempted')
    command=['/usr/bin/systemd-run','--wait','--collect','--unit=fdec282-case-token-check-v1',
             '--property=MemoryMax=9663676416','--property=MemorySwapMax=0','--property=CPUQuota=200%',
             '--property=TasksMax=128','--property=RuntimeMaxSec=1800','--property=PrivateNetwork=yes',
             '--property=RestrictAddressFamilies=AF_ALG','--property=ProtectSystem=strict',
             '--property=ReadWritePaths='+str(BASE),'--property=NoNewPrivileges=yes','--property=PrivateTmp=yes',
             '--property=LimitCORE=0','--property=UMask=0077','--property=StandardInput=null','--property=StandardOutput=null',
             '--property=StandardError=file:'+str(stderr),'/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8',
             '/usr/bin/python3','-I','-B',str(BASE/'token_counts.py')]
    try: run=subprocess.run(command,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=1850,check=False)
    except subprocess.TimeoutExpired: raise RuntimeError('token unit timed out; reconcile before continuing')
    if not terminal('fdec282-case-token-check-v1'): raise RuntimeError('token unit state requires reconciliation')
    if run.returncode!=0: raise RuntimeError('token check failed; protected evidence retained')
    info=report.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077: raise RuntimeError('invalid token report')
    value=json.loads(report.read_bytes()); counts=value.get('counts',{})
    if value.get('phase')!='complete' or set(counts)!=set(('F16','Q8','Q4')) or any(set(counts[f])!=set(('provider_833','provider_1234','base_encoder')) for f in counts):
        raise RuntimeError('incomplete token report')
    for roles in counts.values():
        for role,count in roles.items():
            if isinstance(count,bool) or not isinstance(count,int) or not 512<count<=2048 or (role!='base_encoder' and count+512>2048):
                raise RuntimeError('invalid token count')
    print('Guarded long-input token counts verified for all formats and roles.')
    return 0
if __name__=='__main__': raise SystemExit(main())
