#!/usr/bin/env python3
"""Bind the completed matrix and run the corrected scorer in isolation."""
import hashlib
import json
import os
import stat
import subprocess
from pathlib import Path
ROOT=Path('/root/fdec281-security-20261205')

def load(path):
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077: raise RuntimeError('invalid private input')
    return json.loads(path.read_bytes())
def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    if os.geteuid()!=0: raise RuntimeError('private root required')
    for path in (Path('/root'),ROOT,ROOT/'cases'):
        info=path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700 or path.resolve(strict=True)!=path:
            raise RuntimeError('invalid private root')
    before=load(ROOT/'verified-before.json'); after=load(ROOT/'verified-after.json')
    if before.get('stage')!='before' or after.get('stage')!='after' or before.get('phase')!='complete' or after.get('phase')!='complete':
        raise RuntimeError('input verification incomplete')
    for field in ('corpus_sha256','binary_corpus_sha256','case_sha256','manifest_sha256','runtime_sha256','wrapper_sha256'):
        if before.get(field)!=after.get(field): raise RuntimeError('input verification mismatch')
    matrix=load(ROOT/'matrix.json')
    if matrix.get('phase')!='complete' or matrix.get('real_mail') is not False or [(r.get('format'),r.get('unit_exit'),r.get('status')) for r in matrix.get('units',[])]!=[(x,0,'complete') for x in ('TECH','F16','Q8','Q4')]:
        raise RuntimeError('encoder matrix incomplete')
    exe=ROOT/'target-v2/release/fdec273-private-security-score'; sidecar=ROOT/'score-v2.sha256'
    for path in (exe,sidecar):
        info=path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077: raise RuntimeError('invalid scorer artifact')
    if sha(exe)!=sidecar.read_text(encoding='ascii').strip(): raise RuntimeError('scorer changed')
    if os.path.lexists(ROOT/'reason-aggregate.json') or os.path.lexists(ROOT/'score-v2.stderr'): raise RuntimeError('scorer already attempted')
    args=['/usr/bin/systemd-run','--wait','--collect','--unit=fdec281-score-v2',
          '--property=MemoryMax=1073741824','--property=MemorySwapMax=0','--property=CPUQuota=100%',
          '--property=TasksMax=32','--property=RuntimeMaxSec=120','--property=LimitCORE=0',
          '--property=UMask=0077','--property=PrivateNetwork=yes','--property=RestrictAddressFamilies=AF_ALG',
          '--property=ProtectSystem=strict','--property=ReadWritePaths='+str(ROOT),'--property=NoNewPrivileges=yes',
          '--property=PrivateTmp=yes','--property=StandardInput=null','--property=StandardOutput=null',
          '--property=StandardError=file:'+str(ROOT/'score-v2.stderr'),'/usr/bin/env','-i','PATH=/usr/bin:/bin',
          'LC_ALL=C.UTF-8',str(exe)]
    try: run=subprocess.run(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=140,check=False)
    except subprocess.TimeoutExpired: raise RuntimeError('scorer timeout; reconcile unit before proceeding')
    active=subprocess.run(['/usr/bin/systemctl','is-active','--quiet','fdec281-score-v2'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=False)
    if active.returncode not in (3,4): raise RuntimeError('scorer unit requires reconciliation')
    if run.returncode!=0: raise RuntimeError('scorer failed; protected diagnostics retained')
    result=load(ROOT/'reason-aggregate.json')
    if result.get('phase')!='complete' or result.get('real_mail') is not False or result.get('production_guard_executed') is not False:
        raise RuntimeError('invalid aggregate')
    print('Private reason aggregate completed.')

if __name__=='__main__': main()
