#!/usr/bin/env python3
"""Run one isolated, provenance-bound selected-Q8 guard case."""
import hashlib
import json
import os
import resource
import signal
import stat
import subprocess
import sys
import time
import types
from pathlib import Path

ROOT = Path('/root/fdec291-private-q8-guard-20261206')
VERIFY_SHA = '40d4556a3097b37ee1a393211c98464934722e2aed1490b1eca29c598de2a7e1'
BUILDER_SHA = 'd06cb785756bbb7d39c454b2384c40296fe2c0bbbc54d4dd4e22b3c740532176'
SCRIPTS = ROOT/'source/Tasks/items/ai/FDEC-291-private-q8-shared-guard-check/scripts'

def verifier():
    for path in (Path('/root'),ROOT,ROOT/'source',ROOT/'source/Tasks',ROOT/'source/Tasks/items',ROOT/'source/Tasks/items/ai',SCRIPTS.parent,SCRIPTS):
        info=path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o022 or path.resolve(strict=True) != path:
            raise RuntimeError('invalid case bootstrap directory')
        if path in (Path('/root'),ROOT) and stat.S_IMODE(info.st_mode) != 0o700:
            raise RuntimeError('case root is not owner-only')
    path=SCRIPTS/'verify_private.py'
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as file:
        info=os.fstat(file.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) & 0o022:
            raise RuntimeError('invalid case verifier')
        data=file.read(65537).replace(b'\r\n',b'\n')
    if len(data)>65536 or hashlib.sha256(data).hexdigest()!=VERIFY_SHA: raise RuntimeError('case verifier identity mismatch')
    module=types.ModuleType('fdec291_case_verifier'); module.__file__=str(path)
    exec(compile(data,str(path),'exec'),module.__dict__)
    return module

def save(path,data):
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w',encoding='ascii') as file:
        json.dump(data,file,sort_keys=True,separators=(',',':'));file.flush();os.fsync(file.fileno())

def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    if os.geteuid()!=0 or sys.version_info[:2]!=(3,13) or sys.argv[1:] not in (['default'],['private']):
        raise RuntimeError('invalid private case')
    mode=sys.argv[1]; check=verifier(); common=check.load_common()
    group=common.isolation('fdec291-case-'+mode)
    before=check.verify(); self_sha=common.sha(Path(__file__))
    build_path=ROOT/'build-attestation.json'; common.private(build_path); build_sha=common.sha(build_path)
    build=json.loads(build_path.read_bytes())
    if (build.get('schema')!='fdec291-build/v1' or build.get('phase')!='complete'
            or build.get('test_only') is not True or build.get('source_revision')!='5d7465a'
            or build.get('controller_sha256')!=BUILDER_SHA or build.get('verification')!=before):
        raise RuntimeError('build proof mismatch')
    record=build['builds'][mode]; binary=Path(record['binary'])
    target=ROOT/('target-'+mode)
    if binary.parent != target/'release/deps' or not binary.name.startswith('fdemailclassifier_core-'):
        raise RuntimeError('unexpected build artifact')
    common.private(binary)
    if common.sha(binary)!=record['sha256'] or record['private_hits']!=(0 if mode=='default' else 3):
        raise RuntimeError('build artifact changed')
    for path in (ROOT/(mode+'-probe.json'),ROOT/(mode+'-case.json'),ROOT/(mode+'-stdout.log'),ROOT/(mode+'-stderr.log')):
        if os.path.lexists(path): raise RuntimeError('case already attempted')
    stdout_fd=os.open(ROOT/(mode+'-stdout.log'),os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    stderr_fd=os.open(ROOT/(mode+'-stderr.log'),os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','FDEC291_ROOT':str(ROOT),'FDEC291_MODE':mode,'RUST_BACKTRACE':'0'}
    command=[str(binary),'fdec291_selected_q8_shared_guard_probe','--ignored','--test-threads=1']
    started=time.monotonic()
    try:
        with os.fdopen(stdout_fd,'wb') as stdout, os.fdopen(stderr_fd,'wb') as stderr:
            proc=subprocess.Popen(command,cwd=ROOT/'source',env=env,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,start_new_session=True)
            try: code=proc.wait(timeout=1800)
            except BaseException:
                os.killpg(proc.pid,signal.SIGKILL);proc.wait();raise
            stdout.flush();stderr.flush();os.fsync(stdout.fileno());os.fsync(stderr.fileno())
    except BaseException:
        raise
    elapsed=time.monotonic()-started
    if code!=0: raise RuntimeError('private guard probe failed; inspect protected logs')
    probe_path=ROOT/(mode+'-probe.json');common.private(probe_path)
    probe=json.loads(probe_path.read_bytes())
    expected={'schema':'fdec291-probe/v1','mode':mode,'real_mail':False,
              'safe_allow':3 if mode=='private' else 0,'default_deny':0 if mode=='private' else 3,
              'marker_rejections':81 if mode=='private' else 0,'wrong_purpose':3 if mode=='private' else 0,
              'invalid_span':3 if mode=='private' else 0,'cancelled':3 if mode=='private' else 0,
              'swapped_lineage_rejected':True,'duplicate_lineage_rejected':True,
              'security_feature_count':1024,'security_repeat_equal':True,'budget_released':True}
    if probe!=expected: raise RuntimeError('private probe aggregate mismatch')
    events={k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
    if any(events.get(k,-1)!=0 for k in ('oom','oom_kill','max')): raise RuntimeError('case resource failure')
    if check.verify()!=before or common.sha(binary)!=record['sha256'] or common.sha(build_path)!=build_sha or common.sha(Path(__file__))!=self_sha:
        raise RuntimeError('case inputs changed')
    save(ROOT/(mode+'-case.json'),{'schema':'fdec291-case/v1','phase':'complete','mode':mode,'real_mail':False,
         'source_revision':'5d7465a','runner_sha256':self_sha,'verification':before,
         'build_sha256':build_sha,'binary_sha256':record['sha256'],'probe_sha256':common.sha(probe_path),
         'stdout_sha256':common.sha(ROOT/(mode+'-stdout.log')),'stderr_sha256':common.sha(ROOT/(mode+'-stderr.log')),
         'elapsed_seconds':elapsed,'child_peak_rss_bytes':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss*1024,
         'cgroup_peak_bytes':int((group/'memory.peak').read_text()),'events':events})
    print('Private selected-Q8 guard case completed:',mode)

if __name__ == '__main__':
    main()
