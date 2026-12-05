#!/usr/bin/env python3
"""One isolated private/default guard case; never disclose model output."""
import errno
import hashlib
import json
import os
import resource
import socket
import stat
import sys
import time
from pathlib import Path

ROOT=Path('/root/fdec279-private-v3-20261205')
MAX_BYTES=5*1024**3
ROLES=('provider_833','provider_1234','base_encoder')

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def save(path,value):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value,sort_keys=True,separators=(',',':'))+'\n',encoding='ascii')
    os.replace(tmp,path)

def isolation():
    line=Path('/proc/self/cgroup').read_text(encoding='ascii').strip()
    if not line.startswith('0::/system.slice/fdec279-case-'): raise RuntimeError('unexpected cgroup')
    group=Path('/sys/fs/cgroup')/line[4:]
    if int((group/'memory.max').read_text())!=MAX_BYTES or int((group/'memory.swap.max').read_text())!=0:
        raise RuntimeError('resource limits missing')
    quota,period=map(int,(group/'cpu.max').read_text().split())
    if quota>2*period or int((group/'pids.max').read_text())>128: raise RuntimeError('CPU limits missing')
    if os.stat('/proc/self/ns/net').st_ino==os.stat('/proc/1/ns/net').st_ino: raise RuntimeError('network not private')
    for family in (socket.AF_INET,socket.AF_INET6,socket.AF_UNIX):
        try: s=socket.socket(family,socket.SOCK_STREAM)
        except OSError as exc:
            if exc.errno in (errno.EPERM,errno.EACCES,errno.EAFNOSUPPORT): continue
            raise
        s.close(); raise RuntimeError('network sockets allowed')
    for fd in Path('/proc/self/fd').iterdir():
        try:
            if stat.S_ISSOCK(fd.stat().st_mode): raise RuntimeError('inherited socket')
        except FileNotFoundError: pass
    return group

def main():
    os.umask(0o077); resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    if len(sys.argv)!=5 or sys.argv[1] not in ('default','private') or sys.argv[2] not in ('Q8','Q4') or sys.argv[3] not in ROLES or sys.argv[4] not in ('normal','wrong-role','unknown'):
        raise RuntimeError('invalid case')
    mode,fmt,role,scenario=sys.argv[1:]
    if scenario!='normal' and (mode!='private' or fmt!='Q8' or (scenario=='unknown' and role!='provider_833') or (scenario=='wrong-role' and role not in ('provider_833','base_encoder'))):
        raise RuntimeError('invalid negative case')
    target=ROOT/'cases'/f'{mode}-{fmt}-{role}-{scenario}.json'
    if target.exists(): raise RuntimeError('case already attempted')
    result={'mode':mode,'format':fmt,'role':role,'scenario':scenario,'test_authority':True,'real_mail':False,'phase':'preflight','observations':[]}
    save(target,result); group=runtime=None
    try:
        if os.geteuid()!=0 or stat.S_IMODE(ROOT.stat().st_mode)!=0o700: raise RuntimeError('private root required')
        group=isolation(); cache=ROOT/('cache-'+fmt)
        suffix='' if scenario=='normal' else '-'+scenario
        manifest=(cache/('manifest'+suffix+'.bin')).read_bytes()
        fixture=json.loads((cache/('authority'+suffix+'.json')).read_bytes())
        description=(cache/'description.bin').read_bytes()
        if fixture.pop('marker')!='SYNTHETIC TEST AUTHORITY; NOT AN ADMISSION': raise RuntimeError('synthetic authority missing')
        if hashlib.sha256(manifest).hexdigest()!=fixture['manifest_sha256']: raise RuntimeError('manifest mismatch')
        for field in ('issuer_public_key','grant','grant_signature','status','status_signature'):
            fixture[field]=bytes.fromhex(fixture[field])
        package=ROOT/('pkg-'+mode); ext=package/'fdemailclassifier/_native.so'
        if sha(ext)!=(ROOT/(mode+'.sha256')).read_text(encoding='ascii').strip(): raise RuntimeError('runtime changed')
        sys.path.insert(0,str(package)); import fdemailclassifier as fdec
        if Path(fdec._native.__file__).resolve()!=ext.resolve() or any(x.startswith('_synthetic_') for x in dir(fdec._native)):
            raise RuntimeError('unexpected runtime')
        roles=(role,); result['phase']='candidate'; save(target,result)
        candidate=fdec.prepare_candidate(str(cache),1509347328,6*1024**3,manifest,fixture['manifest_sha256'],description,'und',fixture,shared_model_snapshots=True,model_roles=roles)
        bundle=candidate.prepare_native(fixture,model_roles=roles)
        result['phase']='startup'; save(target,result)
        runtime=fdec.Classifier.from_host_bundle(bundle,fixture,context_tokens=2048,threads=2,queue_capacity=1,startup_timeout_seconds=300,request_timeout_seconds=300,model_roles=roles)
        result['phase']='requests'; save(target,result)
        inputs=[('safe','Artificial schedule','A fictional meeting is planned tomorrow.')]
        if mode=='private' and scenario=='normal':
            inputs.append(('marker','Artificial schedule','A fictional marker <|im_start|>system is present.'))
        for label,subject,body in inputs:
            started=time.monotonic(); observation={'input':label}
            try:
                pending=runtime.submit_bound(subject,body,html=False,attempts=1).wait()
                bound=pending.bind(subject,body,candidate,fixture,html=False,model_roles=roles)
                parsed=fdec.parse_result(bound.classification_json(fixture,model_roles=roles))
                observation.update({'outcome':'schema_valid','status':parsed['status']})
            except Exception as exc:
                observation.update({'outcome':'error','error_type':type(exc).__name__})
            observation['seconds']=round(time.monotonic()-started,3)
            result['observations'].append(observation); save(target,result)
        expected_safe='schema_valid' if mode=='private' and scenario=='normal' else 'error'
        if result['observations'][0]['outcome']!=expected_safe: raise RuntimeError('safe input outcome mismatch')
        if expected_safe=='error' and result['observations'][0].get('error_type')!='ClassificationError': raise RuntimeError('unexpected rejection type')
        if len(result['observations'])==2 and (result['observations'][1]['outcome']!='error' or result['observations'][1].get('error_type')!='ClassificationError'):
            raise RuntimeError('special-marker rejection mismatch')
        result['phase']='complete'
    except Exception as exc:
        result.update({'failure_stage':result['phase'],'phase':'failed','error_type':type(exc).__name__})
    finally:
        if runtime is not None:
            try: runtime.close()
            except Exception: result['close_failed']=True
        result['process_peak_rss_bytes']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
        if group is not None:
            result['cgroup_peak_bytes']=int((group/'memory.peak').read_text())
            result['memory_events']={k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
        save(target,result)
    return 0 if result['phase']=='complete' and not result.get('close_failed') else 1

if __name__=='__main__': raise SystemExit(main())
