#!/usr/bin/env python3
"""Launch or reconcile the bounded private synthetic CPU build."""
import hashlib
import json
import shlex
import subprocess
import sys
from pathlib import Path
import prepare_vps

HOST = prepare_vps.HOST
ROOT = '/root/fdec304-q8kv-v3-20261206'
SCRIPT = Path(__file__).parent
REMOTE = r'''
import hashlib,json,os,stat,subprocess,sys
from pathlib import Path
root=Path('/root/fdec304-q8kv-v3-20261206'); unit='fdec304-v3-build'
fields=('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus','ControlGroup')
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def show():
 p=subprocess.run(['/usr/bin/systemctl','show',unit+'.service','--no-pager']+['--property='+x for x in fields],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,timeout=30)
 values=dict(line.split('=',1) for line in p.stdout.splitlines())
 if p.returncode not in (0,4) or set(values)!=set(fields): raise RuntimeError('unit status unavailable')
 return values
def save(path,value):
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w',encoding='ascii') as f: json.dump(value,f,sort_keys=True); f.flush(); os.fsync(f.fileno())
def sync():
 fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 try: os.fsync(fd)
 finally: os.close(fd)
for p in (Path('/root'),root):
 i=p.lstat()
 if not stat.S_ISDIR(i.st_mode) or i.st_uid!=0 or stat.S_IMODE(i.st_mode)&0o077: raise RuntimeError('invalid private directory')
for name,digest in SCRIPTS.items():
 p=root/name; i=p.lstat()
 if not stat.S_ISREG(i.st_mode) or i.st_uid!=0 or i.st_nlink!=1: raise RuntimeError('invalid build script')
 if ACTION=='start': p.chmod(0o600)
 if stat.S_IMODE(p.stat().st_mode)&0o077 or sha(p)!=digest: raise RuntimeError('build script mismatch')
if sha(root/'source-overlays-v2.json')!=OVERLAYS: raise RuntimeError('overlay manifest mismatch')
state=show(); intent=root/'build-start-uncertain.json'; proof=root/'build-terminal.json'
if ACTION=='start':
 if state['LoadState']!='not-found' or any(os.path.lexists(root/x) for x in ('target','build-start-uncertain.json','build-terminal.json','build-unit.out','build-unit.err')): raise RuntimeError('prior build requires reconciliation')
 save(intent,{'schema':'fdec304-v3-build-intent/v1','unit':unit,'scripts':SCRIPTS,'overlays_sha256':OVERLAYS}); sync()
 cmd=['/usr/bin/systemd-run','--unit='+unit,'--quiet','--no-block','--property=RemainAfterExit=yes',
 '--property=PrivateNetwork=yes','--property=RestrictAddressFamilies=AF_ALG','--property=MemoryMax=9663676416',
 '--property=MemorySwapMax=0','--property=CPUQuota=200%','--property=TasksMax=128','--property=RuntimeMaxSec=3600',
 '--property=LimitCORE=0','--property=UMask=0077','--property=ProtectSystem=strict','--property=ReadWritePaths='+str(root),
 '--property=NoNewPrivileges=yes','--property=PrivateTmp=yes','--property=StandardInput=null',
 '--property=StandardOutput=file:'+str(root/'build-unit.out'),'--property=StandardError=file:'+str(root/'build-unit.err'),
 '/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8','FDEC304_OVERLAYS_SHA='+OVERLAYS,'/bin/bash',str(root/'build_v3.sh')]
 if subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30).returncode: raise RuntimeError('start uncertain; reconcile the same unit')
 print('Started isolated synthetic CPU builds'); sys.exit(0)
if ACTION!='finish' or json.loads(intent.read_bytes()).get('scripts')!=SCRIPTS: raise RuntimeError('invalid reconciliation')
expected=('loaded','active','exited','success','1','0')
if tuple(state[k] for k in fields[:6])!=expected:
 if state['LoadState']=='not-found' or (state['LoadState']=='loaded' and state['ActiveState'] in ('active','activating')):
  print('Synthetic builds still running or not yet observable'); sys.exit(0)
 raise RuntimeError('build failed or uncertain; preserve and inspect same unit')
group=Path('/sys/fs/cgroup/system.slice')/(unit+'.service')
if state['ControlGroup'] not in ('','/system.slice/'+unit+'.service'): raise RuntimeError('unexpected cgroup')
if group.exists() and dict(line.split() for line in (group/'cgroup.events').read_text().splitlines()).get('populated')!='0': raise RuntimeError('build still populated')
binary={}
for mode in ('baseline','q8'):
 p=Path((root/('binary-'+mode+'.txt')).read_text().strip())
 if not p.is_file() or root/'target' not in p.parents: raise RuntimeError('missing build artifact')
 binary[mode]={'sha256':sha(p),'path':str(p)}
save(proof,{'schema':'fdec304-v3-build-terminal/v1','phase':'complete','unit':unit,'state':state,'scripts':SCRIPTS,'overlays_sha256':OVERLAYS,'binaries':binary}); sync()
if subprocess.run(['/usr/bin/systemctl','stop',unit+'.service'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30).returncode: raise RuntimeError('stop requires reconciliation')
intent.unlink(); sync(); print('Recorded isolated synthetic builds')
'''


def main():
    if len(sys.argv)!=2 or sys.argv[1] not in ('start','finish'):
        raise SystemExit('Usage: launch_build.py start|finish')
    scripts = {name:hashlib.sha256((SCRIPT/name).read_bytes()).hexdigest() for name in ('build_v3.sh','check_staging_v3.py')}
    overlays = {name:hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in prepare_vps.FILES}
    digest = hashlib.sha256(json.dumps(overlays,sort_keys=True).encode()).hexdigest()
    if sys.argv[1]=='start':
        for name in scripts:
            subprocess.run(['scp',str(SCRIPT/name),HOST+':'+ROOT+'/'+name],check=True,timeout=120)
    source = 'ACTION='+repr(sys.argv[1])+'\nSCRIPTS='+repr(scripts)+'\nOVERLAYS='+repr(digest)+'\n'+REMOTE
    result = subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=15',HOST,'python3','-I','-B','-'],
                            input=source.encode(),timeout=60)
    raise SystemExit(result.returncode)


if __name__ == '__main__':
    main()
