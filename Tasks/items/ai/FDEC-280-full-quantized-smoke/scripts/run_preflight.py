#!/usr/bin/env python3
"""Run each no-inference candidate preflight once in an isolated unit."""
import json
import os
import stat
import subprocess
from pathlib import Path
ROOT=Path('/root/fdec280-full-v4-20261205')
PYTHON='/root/fdec267-quantization-20261205/venv/bin/python'
os.umask(0o077)
if os.geteuid()!=0: raise RuntimeError('private root required')
for path in (Path('/root'),ROOT,ROOT/'cases'):
    info=path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700 or path.resolve(strict=True)!=path:
        raise RuntimeError('private output directory invalid')
before=ROOT/'verification-before-final.json'; info=before.lstat()
if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077:
    raise RuntimeError('before verification invalid')
verified=json.loads(before.read_bytes())
if verified.get('stage')!='before' or verified.get('phase')!='complete': raise RuntimeError('before verification incomplete')
for fmt in ('F16','Q8','Q4'):
    report=ROOT/'cases'/('preflight3-'+fmt+'.json'); stderr=ROOT/'cases'/('preflight3-'+fmt+'.stderr')
    if os.path.lexists(report) or os.path.lexists(stderr): raise RuntimeError('preflight already attempted')
    command=['/usr/bin/systemd-run','--wait','--collect','--unit=fdec280-case-v4c-preflight-'+fmt,
             '--property=MemoryMax=9663676416','--property=MemorySwapMax=0',
             '--property=CPUQuota=200%','--property=TasksMax=128','--property=RuntimeMaxSec=600',
             '--property=PrivateNetwork=yes','--property=RestrictAddressFamilies=AF_ALG',
             '--property=ProtectSystem=strict','--property=ReadWritePaths='+str(ROOT),
             '--property=NoNewPrivileges=yes','--property=PrivateTmp=yes',
             '--property=StandardInput=null','--property=StandardOutput=null',
             '--property=StandardError=file:'+str(stderr),'/usr/bin/env','-i','PATH=/usr/bin:/bin',
             'LC_ALL=C.UTF-8',PYTHON,'-I','-B',str(ROOT/'preflight.py'),fmt]
    result=subprocess.run(command,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=650,check=False)
    if not report.is_file(): raise RuntimeError('missing preflight report')
    data=json.loads(report.read_bytes())
    if result.returncode!=0 or data.get('phase')!='complete' or data.get('format')!=fmt or data.get('inference') is not False:
        raise RuntimeError('preflight failed: '+fmt)
    if any(data.get('memory_events',{}).get(k,-1)!=0 for k in ('oom','oom_kill','max')): raise RuntimeError('preflight memory limit')
    print(fmt,'preflight complete',flush=True)
