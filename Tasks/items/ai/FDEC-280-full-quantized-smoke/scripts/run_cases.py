#!/usr/bin/env python3
"""Run three full-classifier cases sequentially and retain all outcomes."""
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

ROOT=Path('/root/fdec280-full-v4-20261205')
WORKER=ROOT/'full_case.py'
PYTHON='/root/fdec267-quantization-20261205/venv/bin/python'
if os.geteuid()!=0: raise RuntimeError('private root required')
for path in (Path('/root'),ROOT,ROOT/'cases'):
    info=path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700 or path.resolve(strict=True)!=path:
        raise RuntimeError('private output directory invalid')
if os.path.lexists(ROOT/'__pycache__'): raise RuntimeError('unexpected harness bytecode cache')
sys.path.insert(0,str(ROOT))
from full_case import PRIVATE, WRAPPER_SHA, initial_save, save, secure_output_directory, secure_runtime_package, sha, normalized_sha

def protected_file(path):
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077:
        raise RuntimeError('private verification file invalid')

def validate_before(verified,corpus_sha,runtime_sha,wrapper_sha,wrapper_normalized,manifests):
    if verified.get('stage')!='before' or verified.get('phase')!='complete': raise RuntimeError('before verification incomplete')
    if verified.get('corpus_sha256')!=corpus_sha or verified.get('runtime_sha256')!=runtime_sha:
        raise RuntimeError('before verification binding mismatch')
    if verified.get('wrapper_raw_sha256')!=wrapper_sha or verified.get('wrapper_normalized_sha256')!=wrapper_normalized or wrapper_normalized!=WRAPPER_SHA:
        raise RuntimeError('before wrapper binding mismatch')
    if verified.get('manifest_sha256')!=manifests: raise RuntimeError('before manifest binding mismatch')

def available():
    for line in Path('/proc/meminfo').read_text(encoding='ascii').splitlines():
        if line.startswith('MemAvailable:'): return int(line.split()[1])*1024
    raise RuntimeError('available memory unknown')

def summarize_case(fmt,case,unit_exit):
    if case.get('format')!=fmt: raise RuntimeError('case identity mismatch')
    observations=case.get('observations',[])
    if not isinstance(observations,list) or any(not isinstance(row,dict) for row in observations):
        raise RuntimeError('invalid observations')
    valid=sum(row.get('outcome')=='schema_valid' for row in observations)
    errors=sum(row.get('outcome')=='error' for row in observations)
    events=case.get('memory_events',{})
    metrics_ok=(isinstance(case.get('cgroup_peak_bytes'),int) and case['cgroup_peak_bytes']>0 and
                not case.get('cgroup_metrics_unavailable') and isinstance(events,dict) and
                all(events.get(k,-1)==0 for k in ('oom','oom_kill')) and
                isinstance(events.get('max'),int) and events['max']>=0)
    row={'format':fmt,'phase':case.get('phase'),'unit_exit':unit_exit,
         'observations':len(observations),'schema_valid':valid,'errors':errors,
         'memory_metrics_ok':metrics_ok,'memory_max_events':events.get('max') if isinstance(events,dict) else None}
    failed=(unit_exit!=0 or case.get('phase')!='complete' or case.get('close_failed') or
            len(observations)!=24 or valid!=24 or errors!=0 or not metrics_ok)
    return row,bool(failed)

def main():
    os.umask(0o077)
    secure_output_directory()
    before=ROOT/'verification-before-final.json'; protected_file(before)
    verified=json.loads(before.read_bytes())
    manifests={fmt:sha(ROOT/('cache-'+fmt)/'manifest.bin') for fmt in ('F16','Q8','Q4')}
    package=secure_runtime_package(); wrapper=package/'fdemailclassifier/__init__.py'
    validate_before(verified,sha(ROOT/'corpus.json'),sha(package/'fdemailclassifier/_native.so'),sha(wrapper),normalized_sha(wrapper),manifests)
    for fmt in ('F16','Q8','Q4'):
        path=ROOT/'cases'/('preflight3-'+fmt+'.json')
        protected_file(path)
        data=json.loads(path.read_bytes())
        if data.get('format')!=fmt or data.get('phase')!='complete' or data.get('inference') is not False or any(data.get('memory_events',{}).get(k,-1)!=0 for k in ('oom','oom_kill','max')):
            raise RuntimeError('preflight incomplete')
    target=ROOT/'matrix-summary.json'
    if target.exists(): raise RuntimeError('matrix already attempted')
    summary={'phase':'running','cases':[],'test_authority':True,'real_mail':False}
    initial_save(target,summary)
    failed=False
    for fmt in ('F16','Q8','Q4'):
        report=ROOT/'cases'/(fmt+'.json'); stderr=ROOT/'cases'/(fmt+'.stderr')
        if os.path.lexists(report) or os.path.lexists(stderr): raise RuntimeError('case already attempted')
        if available()<11*1024**3:
            summary['phase']='stopped_insufficient_headroom'; save(target,summary); return 1
        unit='fdec280-case-v4-'+fmt
        command=['/usr/bin/systemd-run','--wait','--collect','--unit='+unit,
                 '--property=MemoryMax=9663676416','--property=MemorySwapMax=0',
                 '--property=CPUQuota=200%','--property=TasksMax=128','--property=RuntimeMaxSec=3600',
                 '--property=PrivateNetwork=yes','--property=RestrictAddressFamilies=AF_ALG',
                 '--property=ProtectSystem=strict','--property=ReadWritePaths='+str(ROOT),
                 '--property=NoNewPrivileges=yes','--property=PrivateTmp=yes',
                 '--property=StandardInput=null','--property=StandardOutput=null',
                 '--property=StandardError=file:'+str(stderr),'/usr/bin/env','-i','PATH=/usr/bin:/bin',
                 'LC_ALL=C.UTF-8',PYTHON,'-I','-B',str(WORKER),fmt]
        try:
            proc=subprocess.run(command,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=3650,check=False)
        except subprocess.TimeoutExpired:
            summary['phase']='controller_timeout_reconciliation_required'; save(target,summary); return 1
        active=subprocess.run(['/usr/bin/systemctl','is-active','--quiet',unit],stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=False)
        if active.returncode not in (3,4):
            summary['phase']='unit_state_reconciliation_required'; save(target,summary); return 1
        if not report.is_file():
            summary['cases'].append({'format':fmt,'phase':'no_result','unit_exit':proc.returncode})
            failed=True; save(target,summary)
            print(fmt,'no_result',flush=True)
            continue
        case=json.loads(report.read_bytes())
        row,case_failed=summarize_case(fmt,case,proc.returncode)
        summary['cases'].append(row)
        save(target,summary)
        print(fmt,case.get('phase'),row['observations'],'observations',flush=True)
        if case_failed:
            failed=True
            if case.get('failure_stage')=='preflight':
                summary['phase']='stopped_after_preflight_failure'; save(target,summary); return 1
    summary['phase']='completed_with_failures' if failed else 'complete'; save(target,summary)
    return 1 if failed else 0

if __name__=='__main__': raise SystemExit(main())
