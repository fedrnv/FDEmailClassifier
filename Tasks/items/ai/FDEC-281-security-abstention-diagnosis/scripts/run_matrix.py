#!/usr/bin/env python3
"""Launch a technical preflight and three isolated encoder cases once each."""
import json
import os
import stat
import subprocess
from pathlib import Path
ROOT=Path('/root/fdec281-security-20261205')

def save(path,data,initial=False):
    flags=os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW
    target=path if initial else path.with_suffix('.tmp')
    fd=os.open(target,flags,0o600)
    with os.fdopen(fd,'wb') as f: f.write((json.dumps(data,sort_keys=True)+'\n').encode('ascii'))
    if not initial: os.replace(target,path)

def main():
    os.umask(0o077)
    if os.geteuid()!=0: raise RuntimeError('private root required')
    for path in (Path('/root'),ROOT,ROOT/'cases'):
        info=path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700 or path.resolve(strict=True)!=path:
            raise RuntimeError('invalid private root')
    target=ROOT/'matrix.json'; result={'phase':'running','units':[],'real_mail':False}
    save(target,result,initial=True)
    failed=False
    for fmt in ('TECH','F16','Q8','Q4'):
        unit='fdec281-encoder-'+fmt
        stderr=ROOT/('unit-'+fmt+'.stderr')
        if any(os.path.lexists(ROOT/name) for name in ('features-'+fmt+'.bin','encoder-'+fmt+'.json','encoder-'+fmt+'.stderr','unit-'+fmt+'.stderr')):
            raise RuntimeError('case already attempted')
        available=next(int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:'))
        if available<6*1024**3:
            result['phase']='stopped_insufficient_headroom'; save(target,result); return 1
        args=['/usr/bin/systemd-run','--wait','--collect','--unit='+unit,
              '--property=MemoryMax=5368709120','--property=MemorySwapMax=0','--property=CPUQuota=200%',
              '--property=TasksMax=128','--property=RuntimeMaxSec=900','--property=PrivateNetwork=yes',
              '--property=RestrictAddressFamilies=AF_ALG','--property=ProtectSystem=strict',
              '--property=ReadWritePaths='+str(ROOT),'--property=NoNewPrivileges=yes','--property=PrivateTmp=yes',
              '--property=StandardInput=null','--property=StandardOutput=null','--property=StandardError=file:'+str(stderr),
              '/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8','/usr/bin/python3','-I','-B',str(ROOT/'run_encoder.py'),fmt]
        try: run=subprocess.run(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=950,check=False)
        except subprocess.TimeoutExpired:
            result['phase']='controller_timeout_reconciliation_required'; save(target,result); return 1
        active=subprocess.run(['/usr/bin/systemctl','is-active','--quiet',unit],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=False)
        if active.returncode not in (3,4):
            result['phase']='unit_state_reconciliation_required'; save(target,result); return 1
        report=ROOT/('encoder-'+fmt+'.json')
        ok=run.returncode==0 and report.is_file()
        if ok:
            info=report.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077: raise RuntimeError('invalid report')
            case=json.loads(report.read_bytes())
            ok=case.get('format')==fmt and case.get('inputs')==24 and case.get('real_mail') is False
        result['units'].append({'format':fmt,'unit_exit':run.returncode,'status':'complete' if ok else 'failed'})
        save(target,result); print(fmt,'complete' if ok else 'failed',flush=True)
        if not ok:
            failed=True
            if fmt=='TECH': result['phase']='technical_preflight_failed'; save(target,result); return 1
    result['phase']='completed_with_failures' if failed else 'complete'; save(target,result)
    return int(failed)

if __name__=='__main__': raise SystemExit(main())
