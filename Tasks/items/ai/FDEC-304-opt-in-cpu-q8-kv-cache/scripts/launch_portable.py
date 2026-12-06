#!/usr/bin/env python3
"""Launch or reconcile the portable CPU and Python synthetic build."""
import hashlib
import json
import shlex
import subprocess
import sys
from pathlib import Path
import prepare_vps

HOST=prepare_vps.HOST
ROOT='/root/fdec304-q8kv-v3-20261206'
SCRIPT=Path(__file__).with_name('portable_vps.sh')
STAGE=r'''
import os,stat,sys
from pathlib import Path
root=Path('/root/fdec304-q8kv-v3-20261206'); i=root.lstat()
if not stat.S_ISDIR(i.st_mode) or i.st_uid!=0 or stat.S_IMODE(i.st_mode)&0o077: raise RuntimeError('invalid private root')
fd=os.open(root/'portable_vps.sh',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,'wb') as f: f.write(sys.stdin.buffer.read()); f.flush(); os.fsync(f.fileno())
'''
REMOTE=r'''
import hashlib,json,os,stat,subprocess,sys
from pathlib import Path
root=Path('/root/fdec304-q8kv-v3-20261206'); unit='fdec304-portable'
fields=('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus','ControlGroup')
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,value):
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w',encoding='ascii') as f: json.dump(value,f,sort_keys=True); f.flush(); os.fsync(f.fileno())
def sync():
 fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 try: os.fsync(fd)
 finally: os.close(fd)
def show(name):
 p=subprocess.run(['/usr/bin/systemctl','show',name+'.service','--no-pager']+['--property='+x for x in fields],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,timeout=30)
 result=dict(line.split('=',1) for line in p.stdout.splitlines())
 if p.returncode not in (0,4) or set(result)!=set(fields): raise RuntimeError('unit status unavailable')
 return result
for path in (Path('/root'),root):
 i=path.lstat()
 if not stat.S_ISDIR(i.st_mode) or i.st_uid!=0 or stat.S_IMODE(i.st_mode)&0o077: raise RuntimeError('invalid private root')
script=root/'portable_vps.sh'; i=script.lstat()
if not stat.S_ISREG(i.st_mode) or i.st_uid!=0 or i.st_nlink!=1 or stat.S_IMODE(i.st_mode)&0o077 or sha(script)!=SCRIPT_SHA: raise RuntimeError('portable script changed')
if sha(root/'source-overlays-v2.json')!=OVERLAYS: raise RuntimeError('source overlay changed')
build=json.loads((root/'build-terminal.json').read_bytes())
if build.get('phase')!='complete' or sha(root/'check_staging_v3.py')!=build['scripts']['check_staging_v3.py']: raise RuntimeError('source checker changed')
state=show(unit); intent=root/'portable-start-uncertain.json'; proof=root/'portable-terminal.json'
if ACTION=='start':
 if state['LoadState']!='not-found' or any(os.path.lexists(root/x) for x in ('portable-start-uncertain.json','portable-terminal.json','portable-unit.out','portable-unit.err','portable-case.json')): raise RuntimeError('prior portable attempt requires reconciliation')
 for mode in ('baseline','q8'):
  if show('fdec304-v3-case-'+mode)['LoadState']!='not-found' or not (root/(mode+'-terminal.json')).is_file(): raise RuntimeError('previous case not complete')
 save(intent,{'schema':'fdec304-portable-intent/v1','unit':unit,'script_sha256':SCRIPT_SHA,'overlays_sha256':OVERLAYS}); sync()
 cmd=['/usr/bin/systemd-run','--unit='+unit,'--quiet','--no-block','--property=RemainAfterExit=yes',
 '--property=PrivateNetwork=yes','--property=RestrictAddressFamilies=AF_ALG','--property=MemoryMax=9663676416',
 '--property=MemorySwapMax=0','--property=CPUQuota=200%','--property=TasksMax=128','--property=RuntimeMaxSec=3600',
 '--property=LimitCORE=0','--property=UMask=0077','--property=ProtectSystem=strict','--property=ReadWritePaths='+str(root),
 '--property=NoNewPrivileges=yes','--property=PrivateTmp=yes','--property=StandardInput=null',
 '--property=StandardOutput=file:'+str(root/'portable-unit.out'),'--property=StandardError=file:'+str(root/'portable-unit.err'),
 '/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8','FDEC304_OVERLAYS_SHA='+OVERLAYS,'/bin/bash',str(script)]
 if subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30).returncode: raise RuntimeError('launch uncertain; reconcile the same unit')
 print('Started portable CPU and Python checks'); sys.exit(0)
if ACTION!='finish' or json.loads(intent.read_bytes()).get('script_sha256')!=SCRIPT_SHA: raise RuntimeError('invalid reconciliation')
expected=('loaded','active','exited','success','1','0')
if tuple(state[k] for k in fields[:6])!=expected:
 if state['LoadState']=='not-found' or (state['LoadState']=='loaded' and state['ActiveState'] in ('active','activating')):
  print('Portable CPU and Python checks still running or not yet observable'); sys.exit(0)
 raise RuntimeError('portable check failed; preserve and inspect same unit')
group=Path('/sys/fs/cgroup/system.slice')/(unit+'.service')
if state['ControlGroup'] not in ('','/system.slice/'+unit+'.service'): raise RuntimeError('unexpected cgroup')
if group.exists() and dict(line.split() for line in (group/'cgroup.events').read_text().splitlines()).get('populated')!='0': raise RuntimeError('portable unit still populated')
names=('portable-build.jsonl','portable-build.stderr','portable-case.json','portable-cgroup.json','python-build.out','python-build.stderr',
 'portable-cpu_kv_cache_observation_and_security_boundaries.log','portable-cpu_q8_cache_rejects_real_no_kv_context.log',
 'portable-wide_cpu_kv_cache_preserves_boundaries_and_records_drift.log')
save(proof,{'schema':'fdec304-portable-terminal/v1','phase':'complete','unit':unit,'state':state,'script_sha256':SCRIPT_SHA,'outputs':{name:sha(root/name) for name in names}}); sync()
if subprocess.run(['/usr/bin/systemctl','stop',unit+'.service'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30).returncode: raise RuntimeError('portable stop requires reconciliation')
intent.unlink(); sync(); print('Recorded portable CPU and Python checks')
'''


def main():
    if len(sys.argv)!=2 or sys.argv[1] not in ('start','finish'):
        raise SystemExit('Usage: launch_portable.py start|finish')
    data=SCRIPT.read_bytes(); digest=hashlib.sha256(data).hexdigest()
    overlays={name:hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in prepare_vps.FILES}
    overlay_sha=hashlib.sha256(json.dumps(overlays,sort_keys=True).encode()).hexdigest()
    if sys.argv[1]=='start':
        subprocess.run(['ssh','-o','BatchMode=yes',HOST,'python3 -c '+shlex.quote(STAGE)],input=data,check=True,timeout=60)
    source='ACTION='+repr(sys.argv[1])+'\nSCRIPT_SHA='+repr(digest)+'\nOVERLAYS='+repr(overlay_sha)+'\n'+REMOTE
    result=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=15',HOST,'python3','-I','-B','-'],
                          input=source.encode(),timeout=60)
    raise SystemExit(result.returncode)


if __name__=='__main__':
    main()
