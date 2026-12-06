#!/usr/bin/env python3
"""Start or reconcile one pinned, isolated private recount on the VPS."""
import subprocess
import sys

COMPARE_SHA = '65d6faa7e95fcb74402f8d94d4160131b3a6e1be5db8aecd262cf7d05d23218c'
REMOTE = r"""
import hashlib,json,os,stat,subprocess,sys
from pathlib import Path
root=Path('/root/fdec303-profile-compare-20261206'); unit='fdec303-compare'
fields=('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus','ControlGroup')
python=Path('/root/fdec267-quantization-20261205/venv/bin/python')
python_real=Path('/root/fdec032-candidate-linux-20261204/python/cpython-3.13.5-linux-x86_64-gnu/bin/python3.13')
def read(path,directory=False):
 i=path.lstat(); kind=stat.S_ISDIR if directory else stat.S_ISREG
 if not kind(i.st_mode) or i.st_uid!=0 or stat.S_IMODE(i.st_mode)&0o077 or path.resolve(strict=True)!=path or (not directory and i.st_nlink!=1): raise RuntimeError('invalid private object')
 if directory: return None
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 with os.fdopen(fd,'rb') as f:
  x=os.fstat(f.fileno())
  if (x.st_dev,x.st_ino,x.st_size,x.st_nlink)!=(i.st_dev,i.st_ino,i.st_size,1): raise RuntimeError('private object changed')
  data=f.read(); y=os.fstat(f.fileno())
  if (y.st_dev,y.st_ino,y.st_size,y.st_nlink)!=(x.st_dev,x.st_ino,x.st_size,1): raise RuntimeError('private input changed')
 return data
def save(path,value):
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w',encoding='ascii') as f:
  json.dump(value,f,sort_keys=True,separators=(',',':')); f.flush(); os.fsync(f.fileno())
def sync_root():
 fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 try: os.fsync(fd)
 finally: os.close(fd)
def show():
 p=subprocess.run(['/usr/bin/systemctl','show',unit+'.service','--no-pager']+['--property='+x for x in fields],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,timeout=30)
 values=dict(line.split('=',1) for line in p.stdout.splitlines())
 if p.returncode not in (0,4) or set(values)!=set(fields): raise RuntimeError('unit status unavailable')
 return values
read(Path('/root'),True); read(root,True)
if hashlib.sha256(read(root/'compare.py')).hexdigest()!=EXPECTED: raise RuntimeError('recount code mismatch')
info=python_real.lstat()
if (python.resolve(strict=True)!=python_real or not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o022 or hashlib.sha256(python_real.read_bytes()).hexdigest()!='0eba26d5f04a3673ee264ca406ef286d5025da098c1a24987a8118c23d69153c'):
 raise RuntimeError('interpreter mismatch')
state=show(); intent=root/'start-uncertain.json'; group=Path('/sys/fs/cgroup/system.slice')/(unit+'.service')
if ACTION=='start':
 if state['LoadState']!='not-found' or any(os.path.lexists(root/n) for n in ('start-uncertain.json','terminal.json','aggregate.json')): raise RuntimeError('prior attempt requires reconciliation')
 if group.exists() and dict(line.split() for line in (group/'cgroup.events').read_text().splitlines()).get('populated')!='0': raise RuntimeError('prior cgroup active')
 bootstrap='''import hashlib,os,stat\nfrom pathlib import Path\np=Path('/root/fdec303-profile-compare-20261206/compare.py'); i=p.lstat()\nif not stat.S_ISREG(i.st_mode) or i.st_uid!=0 or i.st_nlink!=1 or stat.S_IMODE(i.st_mode)&0o077 or p.resolve(strict=True)!=p: raise RuntimeError('code invalid')\nfd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\nwith os.fdopen(fd,'rb') as f:\n x=os.fstat(f.fileno()); data=f.read(); y=os.fstat(f.fileno())\nif (x.st_dev,x.st_ino,x.st_size,x.st_nlink)!=(i.st_dev,i.st_ino,i.st_size,1) or (y.st_dev,y.st_ino,y.st_size,y.st_nlink)!=(x.st_dev,x.st_ino,x.st_size,1) or hashlib.sha256(data).hexdigest()!=EXPECTED: raise RuntimeError('code changed')\nexec(compile(data,str(p),'exec'),{'__name__':'__main__','__file__':str(p)})\n'''
 bootstrap='EXPECTED='+repr(EXPECTED)+'\n'+bootstrap
 save(intent,{'schema':'fdec303-uncertain/v1','unit':unit,'code_sha256':EXPECTED})
 sync_root()
 cmd=['/usr/bin/systemd-run','--unit='+unit,'--quiet','--no-block','--property=RemainAfterExit=yes',
 '--property=PrivateNetwork=yes','--property=RestrictAddressFamilies=AF_ALG','--property=MemoryMax=9663676416',
 '--property=MemorySwapMax=0','--property=CPUQuota=200%','--property=TasksMax=128','--property=RuntimeMaxSec=1800',
 '--property=LimitCORE=0','--property=UMask=0077','--property=ProtectSystem=strict','--property=ReadWritePaths='+str(root),
 '--property=NoNewPrivileges=yes','--property=PrivateTmp=yes','--property=StandardInput=null','--property=StandardOutput=null',
 '--property=StandardError=null','/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8',str(python),'-I','-B','-c',bootstrap]
 p=subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30)
 if p.returncode: raise RuntimeError('start uncertain; reconcile the same unit')
 print('Started private profile recount'); sys.exit(0)
if ACTION!='finish' or json.loads(read(intent)).get('code_sha256')!=EXPECTED: raise RuntimeError('invalid reconciliation')
expected=('loaded','active','exited','success','1','0')
proof=root/'terminal.json'
if os.path.lexists(proof):
 record=json.loads(read(proof)); aggregate=read(root/'aggregate.json')
 if (record.get('schema')!='fdec303-terminal/v1' or record.get('unit')!=unit or record.get('phase')!='complete'
     or record.get('code_sha256')!=EXPECTED or record.get('aggregate_sha256')!=hashlib.sha256(aggregate).hexdigest()
     or tuple(record.get('state',{}).get(k) for k in fields[:6])!=expected): raise RuntimeError('saved terminal proof invalid')
 if group.exists() and dict(line.split() for line in (group/'cgroup.events').read_text().splitlines()).get('populated')!='0': raise RuntimeError('unit still populated')
 if state['LoadState']=='loaded' and tuple(state[k] for k in fields[:6])==expected:
  if subprocess.run(['/usr/bin/systemctl','stop',unit+'.service'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30).returncode: raise RuntimeError('stop requires reconciliation')
 elif state['LoadState']!='not-found': raise RuntimeError('saved proof and unit state conflict')
 intent.unlink(); sync_root(); print('Reconciled private profile recount terminal'); sys.exit(0)
if tuple(state[k] for k in fields[:6])!=expected:
 if state['LoadState']=='not-found' or (state['LoadState']=='loaded' and state['ActiveState'] in ('active','activating')):
  print('Private profile recount still running or not yet observable'); sys.exit(0)
 raise RuntimeError('recount failed; preserve and reconcile the same unit')
if state['ControlGroup'] not in ('','/system.slice/'+unit+'.service'): raise RuntimeError('unexpected cgroup')
if group.exists() and dict(line.split() for line in (group/'cgroup.events').read_text().splitlines()).get('populated')!='0': raise RuntimeError('unit still populated')
aggregate=read(root/'aggregate.json')
if json.loads(aggregate).get('phase')!='complete': raise RuntimeError('incomplete aggregate')
save(root/'terminal.json',{'schema':'fdec303-terminal/v1','unit':unit,'phase':'complete','state':state,'code_sha256':EXPECTED,'aggregate_sha256':hashlib.sha256(aggregate).hexdigest()})
sync_root()
if subprocess.run(['/usr/bin/systemctl','stop',unit+'.service'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30).returncode: raise RuntimeError('stop requires reconciliation')
intent.unlink(); sync_root()
print('Recorded private profile recount terminal')
"""


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ('start','finish') or len(COMPARE_SHA) != 64:
        raise SystemExit('Usage: driver.py start|finish, after pinning compare.py')
    program = 'EXPECTED='+repr(COMPARE_SHA)+'\nACTION='+repr(sys.argv[1])+'\n'+REMOTE
    result = subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=15','root@87.106.11.14',
                             'python3','-I','-B','-'],input=program.encode(),timeout=60)
    raise SystemExit(result.returncode)


if __name__ == '__main__':
    main()
