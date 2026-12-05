#!/usr/bin/env python3
"""Check full candidate preparation without starting inference."""
import hashlib
import json
import os
import resource
import stat
import sys
from pathlib import Path
ROOT=Path('/root/fdec280-full-v4-20261205')
if os.path.lexists(ROOT/'__pycache__'): raise RuntimeError('unexpected harness bytecode cache')
sys.path.insert(0,str(ROOT))
from full_case import PRIVATE, ROLES, WRAPPER_SHA, isolation, sha, normalized_sha, save, initial_save, secure_output_directory, secure_runtime_package

def main():
    os.umask(0o077); resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    if len(sys.argv)!=2 or sys.argv[1] not in ('F16','Q8','Q4'): raise RuntimeError('invalid case')
    fmt=sys.argv[1]; path=ROOT/'cases'/('preflight3-'+fmt+'.json')
    if path.exists(): raise RuntimeError('preflight already attempted')
    result={'format':fmt,'phase':'preflight','real_mail':False,'inference':False}
    secure_output_directory(); initial_save(path,result)
    group=None
    try:
        group=isolation(); cache=ROOT/('cache-'+fmt)
        fixture=json.loads((cache/'authority.json').read_bytes())
        if fixture.pop('marker')!='SYNTHETIC TEST AUTHORITY; NOT AN ADMISSION': raise RuntimeError('synthetic authority missing')
        manifest=(cache/'manifest.bin').read_bytes(); description=(cache/'description.bin').read_bytes()
        if hashlib.sha256(manifest).hexdigest()!=fixture['manifest_sha256']: raise RuntimeError('manifest mismatch')
        for field in ('issuer_public_key','grant','grant_signature','status','status_signature'): fixture[field]=bytes.fromhex(fixture[field])
        package=secure_runtime_package(); ext=package/'fdemailclassifier/_native.so'; wrapper=package/'fdemailclassifier/__init__.py'
        if sha(ext)!=(PRIVATE/'private.sha256').read_text(encoding='ascii').strip(): raise RuntimeError('runtime changed')
        if normalized_sha(wrapper)!=WRAPPER_SHA: raise RuntimeError('runtime wrapper changed')
        sys.path.insert(0,str(package)); import fdemailclassifier as fdec
        if Path(fdec.__file__).resolve()!=wrapper.resolve() or Path(fdec._native.__file__).resolve()!=ext.resolve() or any(x.startswith('_synthetic_') for x in dir(fdec._native)):
            raise RuntimeError('unexpected runtime')
        candidate=fdec.prepare_candidate(str(cache),1509347328,6*1024**3,manifest,fixture['manifest_sha256'],description,'und',fixture,shared_model_snapshots=True,model_roles=ROLES)
        bundle=candidate.prepare_native(fixture,model_roles=ROLES)
        result['snapshot_budget_bytes']=candidate.snapshot_budget()[0]
        if result['snapshot_budget_bytes']<=0: raise RuntimeError('empty snapshot')
        result['phase']='complete'
    except Exception as exc:
        result.update({'phase':'failed','error_type':type(exc).__name__})
    finally:
        if group is not None:
            result['cgroup_peak_bytes']=int((group/'memory.peak').read_text())
            result['memory_events']={k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
        save(path,result)
    return 0 if result['phase']=='complete' else 1

if __name__=='__main__': raise SystemExit(main())
