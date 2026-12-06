#!/usr/bin/env python3
"""Count guarded selected-model tokens for the private invented long case."""
import errno
import fcntl
import hashlib
import json
import os
import resource
import socket
import stat
import struct
import subprocess
import types
from pathlib import Path
BASE=Path('/root/fdec282-microbatch-20261205')
ROOT=BASE/'compare-long-small'
FIXTURE=Path('/root/fdec272-release-20261205/source/Tasks/items/ai/FDEC-272-private-runtime-memory-comparison/scripts/prepare_fixtures.py')
FIXTURE_SHA='16ceaca24ad5d192c4cf957078392c71cca81c2c09ab8f0c7891832e4ce9dea7'
REUSE=Path('/root/fdec281-security-20261205/run_encoder.py')
REUSE_SHA='c2b2ddef71568abef7f77ddb1015628aa021f7ac54145542c5e41a627024818c'

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def private(path):
    m=path.lstat()
    if not stat.S_ISREG(m.st_mode) or m.st_uid!=0 or stat.S_IMODE(m.st_mode)&0o077: raise RuntimeError('invalid private file')
def load_source(path,expected):
    raw=path.read_bytes().replace(b'\r\n',b'\n')
    if hashlib.sha256(raw).hexdigest()!=expected: raise RuntimeError('diagnostic source mismatch')
    module=types.ModuleType('trusted_helper'); exec(compile(raw,str(path),'exec'),module.__dict__)
    return module
def save(path,data,initial=False):
    target=path if initial else path.with_suffix('.tmp')
    fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f: f.write((json.dumps(data,sort_keys=True)+'\n').encode('ascii'))
    if not initial: os.replace(target,path)
def sealed(data):
    fd=os.memfd_create('synthetic-token-count',os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
    try:
        with os.fdopen(os.dup(fd),'wb') as f: f.write(data)
        mask=fcntl.F_SEAL_SEAL|fcntl.F_SEAL_SHRINK|fcntl.F_SEAL_GROW|fcntl.F_SEAL_WRITE
        fcntl.fcntl(fd,fcntl.F_ADD_SEALS,mask)
        if fcntl.fcntl(fd,fcntl.F_GET_SEALS)&mask!=mask: raise RuntimeError('input seal failure')
        os.lseek(fd,0,os.SEEK_SET); return fd
    except BaseException:
        os.close(fd); raise
def main():
    os.umask(0o077); resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    if os.geteuid()!=0: raise RuntimeError('private root required')
    for path in (Path('/root'),BASE,ROOT,ROOT/'cases'):
        m=path.lstat()
        if not stat.S_ISDIR(m.st_mode) or m.st_uid!=0 or stat.S_IMODE(m.st_mode)!=0o700 or path.resolve(strict=True)!=path:
            raise RuntimeError('invalid private directory')
    line=Path('/proc/self/cgroup').read_text(encoding='ascii').strip()
    if not line.startswith('0::/system.slice/fdec282-case-token-check'): raise RuntimeError('unexpected cgroup')
    group=Path('/sys/fs/cgroup')/line[4:]
    if int((group/'memory.max').read_text())!=9*1024**3 or int((group/'memory.swap.max').read_text())!=0: raise RuntimeError('memory limits missing')
    quota,period=map(int,(group/'cpu.max').read_text().split())
    if quota>2*period or int((group/'pids.max').read_text())>128 or os.stat('/proc/self/ns/net').st_ino==os.stat('/proc/1/ns/net').st_ino: raise RuntimeError('isolation missing')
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
    before=ROOT/'verification-before-final.json'; private(before); verified=json.loads(before.read_bytes())
    if verified.get('stage')!='before' or verified.get('phase')!='complete': raise RuntimeError('input verification incomplete')
    corpus=ROOT/'corpus.json'; private(corpus)
    if sha(corpus)!=verified['corpus_sha256']: raise RuntimeError('corpus changed')
    row=json.loads(corpus.read_bytes())['rows'][0]
    if row['subject']!=' '.join(row['subject'].split()) or row['body']!=' '.join(row['body'].split()) or not row['body'].isascii():
        raise RuntimeError('unexpected normalization')
    canonical=json.dumps({'body':row['body'],'subject':row['subject']},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8')
    fixture=load_source(FIXTURE,FIXTURE_SHA); reuse=load_source(REUSE,REUSE_SHA)
    values=fixture.identities(); counter=BASE/'token-counter-v3'; sidecar=BASE/'token-counter-v3.sha256'
    token_build=BASE/'token-build-before.json'; build=BASE/'build-before.json'
    for path in (counter,sidecar,token_build,build): private(path)
    t=json.loads(token_build.read_bytes()); b=json.loads(build.read_bytes())
    if t.get('stage')!='before' or t.get('phase')!='complete' or t.get('small_artifact_sha256')!=b.get('small_sha256') or sha(counter)!=t.get('executable_sha256') or sha(counter)!=sidecar.read_text(encoding='ascii').strip():
        raise RuntimeError('token counter changed')
    target=BASE/'token-counts.json'; result={'phase':'running','corpus_sha256':verified['corpus_sha256'],'counts':{}}
    save(target,result,initial=True)
    for fmt in ('F16','Q8','Q4'):
        cache=ROOT/('cache-'+fmt); manifest=cache/'manifest.bin'; private(manifest)
        if sha(manifest)!=verified['manifest_sha256'][fmt]: raise RuntimeError('manifest changed')
        entries={x['path']:x for x in json.loads(manifest.read_bytes())['files']}
        descriptor=entries['runtime-contract.json']; prompt=cache/(descriptor['sha256']+'.json'); private(prompt)
        if sha(prompt)!=descriptor['sha256']: raise RuntimeError('prompt changed')
        system=json.loads(prompt.read_bytes())['system']
        prefix=('<|im_start|>system\n'+system+'<|im_end|>\n<|im_start|>user\n').encode('utf-8')
        suffix=b'<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'
        general=prefix+canonical+suffix
        result['counts'][fmt]={}
        for role in ('provider_833','provider_1234','base_encoder'):
            data,start,end,kind=(canonical,0,len(canonical),'security') if role=='base_encoder' else (general,len(prefix),len(prefix)+len(canonical),'general')
            payload=struct.pack('<III',len(data),start,end)+data
            path,digest,size=values[fmt][role]; model_fd=reuse.sealed_input(path,digest,size,True); input_fd=sealed(payload)
            try:
                run=subprocess.run([str(counter),f'/proc/self/fd/{model_fd}',str(input_fd),kind],pass_fds=(model_fd,input_fd),
                                   stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=300,check=False)
            finally: os.close(input_fd); os.close(model_fd)
            if run.returncode!=0:
                result.update({'phase':'failed','failed_format':fmt,'failed_role':role,'exit_code':run.returncode}); save(target,result); return 1
            count=int(run.stdout.strip())
            if not 512<count<=2048 or kind=='general' and count+512>2048: raise RuntimeError('long token count invalid')
            result['counts'][fmt][role]=count; save(target,result)
    events={key:int(value) for key,value in (line.split() for line in (group/'memory.events').read_text().splitlines())}
    result['cgroup_peak_bytes']=int((group/'memory.peak').read_text()); result['memory_events']=events
    if result['cgroup_peak_bytes']<=0 or any(events.get(k,-1)!=0 for k in ('oom','oom_kill','max')):
        result['phase']='failed_resource_evidence'; save(target,result); return 1
    result['phase']='complete'; save(target,result)
    print('Guarded long-input token counts exceed 512 for every selected role and format.')
    return 0
if __name__=='__main__': raise SystemExit(main())
