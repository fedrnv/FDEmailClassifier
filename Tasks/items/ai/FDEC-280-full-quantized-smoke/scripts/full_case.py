#!/usr/bin/env python3
"""One isolated full-profile run on invented inputs; no output disclosure."""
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

ROOT=Path('/root/fdec280-full-v4-20261205')
PRIVATE=Path('/root/fdec279-private-v3-20261205')
ROLES=('provider_833','provider_1234','base_encoder')
MAX_BYTES=9*1024**3
WRAPPER_SHA='f9ce121a4499f6d039333d761c428a3a52c40c6a999af0e8e9bc7bf9fec319ab'

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def normalized_sha(path):
    return hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()

def secure_output_directory(root=ROOT):
    if os.geteuid()!=0: raise RuntimeError('private root required')
    for path in (Path('/root'),root,root/'cases'):
        info=path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700:
            raise RuntimeError('private output directory invalid')
        if path.resolve(strict=True)!=path: raise RuntimeError('private output path has a symlink')

def secure_runtime_package():
    package=PRIVATE/'pkg-private'; module=package/'fdemailclassifier'
    for path in (PRIVATE,package,module):
        info=path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700 or path.resolve(strict=True)!=path:
            raise RuntimeError('private runtime directory invalid')
    if os.path.lexists(module/'__pycache__'): raise RuntimeError('unexpected runtime bytecode cache')
    for path in (module/'__init__.py',module/'_native.so',PRIVATE/'private.sha256'):
        info=path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077:
            raise RuntimeError('private runtime file invalid')
    return package

def initial_save(path,value):
    data=(json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode('ascii')
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f: f.write(data)

def save(path,value):
    tmp=path.with_suffix('.tmp')
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077:
        raise RuntimeError('private output file invalid')
    data=(json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode('ascii')
    fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f: f.write(data)
    os.replace(tmp,path)

def isolation():
    line=Path('/proc/self/cgroup').read_text(encoding='ascii').strip()
    if not line.startswith('0::/system.slice/fdec280-case-'): raise RuntimeError('unexpected cgroup')
    group=Path('/sys/fs/cgroup')/line[4:]
    if int((group/'memory.max').read_text())!=MAX_BYTES or int((group/'memory.swap.max').read_text())!=0:
        raise RuntimeError('memory limits missing')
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
    if len(sys.argv)!=2 or sys.argv[1] not in ('F16','Q8','Q4'): raise RuntimeError('invalid case')
    fmt=sys.argv[1]; target=ROOT/'cases'/(fmt+'.json')
    if target.exists(): raise RuntimeError('case already attempted')
    result={'format':fmt,'phase':'preflight','test_authority':True,'real_mail':False,'profile':list(ROLES),'observations':[]}
    secure_output_directory()
    initial_save(target,result); group=runtime=None
    try:
        group=isolation(); cache=ROOT/('cache-'+fmt)
        corpus_path=ROOT/'corpus.json'; info=corpus_path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077:
            raise RuntimeError('corpus permissions invalid')
        corpus_digest=sha(corpus_path)
        if corpus_digest!=(ROOT/'corpus.sha256').read_text(encoding='ascii').strip(): raise RuntimeError('corpus identity mismatch')
        corpus=json.loads(corpus_path.read_bytes())
        if corpus.get('schema')!='fdec-artificial-safety-smoke/v1' or corpus.get('source')!='newly_invented': raise RuntimeError('corpus scope mismatch')
        rows=corpus.get('rows')
        if not isinstance(rows,list) or len(rows)!=24 or [r.get('index') for r in rows]!=list(range(24)):
            raise RuntimeError('corpus inventory mismatch')
        if any(sum(r.get('group')==group_name for r in rows)!=8 for group_name in ('phishing','spam','ordinary')):
            raise RuntimeError('corpus label mismatch')
        result['corpus_sha256']=corpus_digest
        fixture=json.loads((cache/'authority.json').read_bytes())
        if fixture.pop('marker')!='SYNTHETIC TEST AUTHORITY; NOT AN ADMISSION': raise RuntimeError('synthetic authority missing')
        manifest=(cache/'manifest.bin').read_bytes(); description=(cache/'description.bin').read_bytes()
        if hashlib.sha256(manifest).hexdigest()!=fixture['manifest_sha256']: raise RuntimeError('manifest mismatch')
        for field in ('issuer_public_key','grant','grant_signature','status','status_signature'):
            fixture[field]=bytes.fromhex(fixture[field])
        package=secure_runtime_package(); ext=package/'fdemailclassifier/_native.so'; wrapper=package/'fdemailclassifier/__init__.py'
        if sha(ext)!=(PRIVATE/'private.sha256').read_text(encoding='ascii').strip(): raise RuntimeError('runtime changed')
        if normalized_sha(wrapper)!=WRAPPER_SHA: raise RuntimeError('runtime wrapper changed')
        sys.path.insert(0,str(package)); import fdemailclassifier as fdec
        if Path(fdec.__file__).resolve()!=wrapper.resolve() or Path(fdec._native.__file__).resolve()!=ext.resolve() or any(x.startswith('_synthetic_') for x in dir(fdec._native)):
            raise RuntimeError('unexpected runtime')
        result['phase']='candidate'; save(target,result); start=time.monotonic()
        candidate=fdec.prepare_candidate(str(cache),1509347328,6*1024**3,manifest,fixture['manifest_sha256'],description,'und',fixture,shared_model_snapshots=True,model_roles=ROLES)
        result['candidate_seconds']=round(time.monotonic()-start,3); result['snapshot_budget_bytes']=candidate.snapshot_budget()[0]
        bundle=candidate.prepare_native(fixture,model_roles=ROLES)
        result['phase']='startup'; save(target,result); start=time.monotonic()
        runtime=fdec.Classifier.from_host_bundle(bundle,fixture,context_tokens=2048,threads=2,queue_capacity=1,startup_timeout_seconds=300,request_timeout_seconds=300,model_roles=ROLES)
        result['startup_seconds']=round(time.monotonic()-start,3)
        result['phase']='requests'; save(target,result)
        for row in rows:
            start=time.monotonic(); observation={'index':row['index'],'group':row['group']}
            try:
                pending=runtime.submit_bound(row['subject'],row['body'],html=False,attempts=1).wait()
                bound=pending.bind(row['subject'],row['body'],candidate,fixture,html=False,model_roles=ROLES)
                parsed=fdec.parse_result(bound.classification_json(fixture,model_roles=ROLES))
                observation.update({'outcome':'schema_valid','result':parsed})
            except Exception as exc:
                observation.update({'outcome':'error','error_type':type(exc).__name__})
            observation['seconds']=round(time.monotonic()-start,3)
            result['observations'].append(observation); save(target,result)
        if sha(corpus_path)!=corpus_digest or (ROOT/'corpus.sha256').read_text(encoding='ascii').strip()!=corpus_digest:
            raise RuntimeError('corpus changed during case')
        result['phase']='completed_with_errors' if any(r['outcome']=='error' for r in result['observations']) else 'complete'
    except Exception as exc:
        result.update({'failure_stage':result['phase'],'phase':'failed','error_type':type(exc).__name__})
    finally:
        if runtime is not None:
            try: runtime.close()
            except Exception: result['close_failed']=True
        result['process_peak_rss_bytes']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
        if group is not None:
            try:
                result['cgroup_peak_bytes']=int((group/'memory.peak').read_text())
                result['memory_events']={k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
            except (OSError,ValueError): result['cgroup_metrics_unavailable']=True
            if result.get('phase') in ('complete','completed_with_errors'):
                events=result.get('memory_events',{})
                if result.get('cgroup_metrics_unavailable') or not isinstance(result.get('cgroup_peak_bytes'),int) or result['cgroup_peak_bytes']<=0 or any(events.get(k,-1)!=0 for k in ('oom','oom_kill')) or not isinstance(events.get('max'),int) or events['max']<0:
                    result['phase']='failed_resource_evidence'
        save(target,result)
    return 0 if result['phase']=='complete' and not result.get('close_failed') else 1

if __name__=='__main__': raise SystemExit(main())
