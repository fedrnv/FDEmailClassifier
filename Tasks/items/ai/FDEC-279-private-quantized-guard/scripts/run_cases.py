#!/usr/bin/env python3
"""Run each isolated guard case once and validate the supervisor record."""
import json
import os
import subprocess
from pathlib import Path

ROOT=Path('/root/fdec279-private-v3-20261205')
WORKER=ROOT/'guard_case.py'
PYTHON='/root/fdec267-quantization-20261205/venv/bin/python'
ROLES=('provider_833','provider_1234','base_encoder')

def available():
    for line in Path('/proc/meminfo').read_text(encoding='ascii').splitlines():
        if line.startswith('MemAvailable:'): return int(line.split()[1])*1024
    raise RuntimeError('available memory unknown')

def main():
    os.umask(0o077)
    results=[]
    cases=[(mode,fmt,role,'normal') for fmt in ('Q8','Q4') for role in ROLES for mode in ('default','private')]
    cases += [('private','Q8','provider_833','wrong-role'),('private','Q8','base_encoder','wrong-role'),('private','Q8','provider_833','unknown')]
    for index,(mode,fmt,role,scenario) in enumerate(cases):
        label=f'{mode}-{fmt}-{role}-{scenario}'
        report=ROOT/'cases'/(label+'.json'); stderr=ROOT/'cases'/(label+'.stderr')
        # The first pair was explicitly run as the bounded preflight and must
        # already be complete; no observed case is ever repeated unchanged.
        if index < 2:
            if not report.is_file(): raise RuntimeError('missing preflight record')
            exit_code=0
        else:
            if report.exists() or stderr.exists(): raise RuntimeError('case already attempted')
            if available()<7*1024**3: raise RuntimeError('insufficient host headroom')
            unit='fdec279-case-v3-'+label
            command=['/usr/bin/systemd-run','--wait','--collect','--unit='+unit,
                     '--property=MemoryMax=5G','--property=MemorySwapMax=0',
                     '--property=CPUQuota=200%','--property=TasksMax=128',
                     '--property=RuntimeMaxSec=1000','--property=PrivateNetwork=yes',
                     '--property=RestrictAddressFamilies=AF_ALG','--property=ProtectSystem=strict',
                     '--property=ReadWritePaths='+str(ROOT),'--property=NoNewPrivileges=yes',
                     '--property=PrivateTmp=yes','--property=StandardInput=null',
                     '--property=StandardOutput=null','--property=StandardError=file:'+str(stderr),
                     PYTHON,'-B',str(WORKER),mode,fmt,role,scenario]
            proc=subprocess.run(command,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=1050,check=False)
            exit_code=proc.returncode
        if not report.is_file(): raise RuntimeError('case has no final report')
        result=json.loads(report.read_bytes())
        if (result.get('mode'),result.get('format'),result.get('role'),result.get('scenario'))!=(mode,fmt,role,scenario):
            raise RuntimeError('case identity mismatch')
        if exit_code!=0 or result.get('phase')!='complete' or result.get('close_failed'):
            raise RuntimeError('case did not complete successfully')
        results.append({'mode':mode,'format':fmt,'role':role,'scenario':scenario,'unit_exit':exit_code})
        print(mode,fmt,role,scenario,'complete',flush=True)
    target=ROOT/'matrix-summary.json'
    with target.open('x',encoding='ascii') as f: json.dump(results,f,sort_keys=True,separators=(',',':'))
    print('All 15 bounded cases completed.',flush=True)

if __name__=='__main__': main()
