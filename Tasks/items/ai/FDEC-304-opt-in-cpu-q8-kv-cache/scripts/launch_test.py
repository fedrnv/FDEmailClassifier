#!/usr/bin/env python3
"""Start or reconcile one bounded synthetic CPU cache test."""
import hashlib
import subprocess
import sys
from pathlib import Path
import prepare_vps

HOST = prepare_vps.HOST
ROOT = prepare_vps.ROOT
SCRIPT = Path(__file__).with_name('run_test_vps.sh')
REMOTE = r'''
import hashlib,json,os,stat,subprocess,sys
from pathlib import Path
root=Path('/root/fdec304-q8kv-20261206'); unit='fdec304-case-'+MODE
fields=('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus','ControlGroup')
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def show(name):
 p=subprocess.run(['/usr/bin/systemctl','show',name+'.service','--no-pager']+['--property='+x for x in fields],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,timeout=30)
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
script=root/'run_test_vps.sh'; i=script.lstat()
if not stat.S_ISREG(i.st_mode) or i.st_uid!=0 or i.st_nlink!=1: raise RuntimeError('invalid test script')
if ACTION=='start': script.chmod(0o600)
if stat.S_IMODE(script.stat().st_mode)&0o077 or sha(script)!=SCRIPT_SHA: raise RuntimeError('test script changed')
build=root/'build-terminal.json'; b=json.loads(build.read_bytes())
if b.get('schema')!='fdec304-build-terminal/v1' or b.get('phase')!='complete': raise RuntimeError('build evidence missing')
state=show(unit); intent=root/(MODE+'-start-uncertain.json'); proof=root/(MODE+'-terminal.json')
if ACTION=='start':
 if state['LoadState']!='not-found' or any(os.path.lexists(root/x) for x in (MODE+'-start-uncertain.json',MODE+'-terminal.json','case-'+MODE+'.log','time-'+MODE+'.txt','cgroup-'+MODE+'.json',MODE+'-unit.out',MODE+'-unit.err')): raise RuntimeError('prior case requires reconciliation')
 other='q8' if MODE=='baseline' else 'baseline'
 if show('fdec304-case-'+other)['LoadState']!='not-found': raise RuntimeError('other case active or unreconciled')
 if MODE=='q8' and not (root/'baseline-terminal.json').is_file(): raise RuntimeError('baseline has not completed')
 save(intent,{'schema':'fdec304-case-intent/v1','unit':unit,'script_sha256':SCRIPT_SHA,'build_sha256':sha(build)}); sync()
 cmd=['/usr/bin/systemd-run','--unit='+unit,'--quiet','--no-block','--property=RemainAfterExit=yes',
 '--property=PrivateNetwork=yes','--property=RestrictAddressFamilies=AF_ALG','--property=MemoryMax=9663676416',
 '--property=MemorySwapMax=0','--property=CPUQuota=200%','--property=TasksMax=128','--property=RuntimeMaxSec=1800',
 '--property=LimitCORE=0','--property=UMask=0077','--property=ProtectSystem=strict','--property=ReadWritePaths='+str(root),
 '--property=NoNewPrivileges=yes','--property=PrivateTmp=yes','--property=StandardInput=null',
 '--property=StandardOutput=file:'+str(root/(MODE+'-unit.out')),'--property=StandardError=file:'+str(root/(MODE+'-unit.err')),
 '/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8','/bin/bash',str(script),MODE]
 if subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30).returncode: raise RuntimeError('launch uncertain; reconcile the same unit')
 print('Started synthetic CPU case:',MODE); sys.exit(0)
if ACTION!='finish' or json.loads(intent.read_bytes()).get('script_sha256')!=SCRIPT_SHA: raise RuntimeError('invalid reconciliation')
expected=('loaded','active','exited','success','1','0')
if tuple(state[k] for k in fields[:6])!=expected:
 if state['LoadState']=='not-found' or (state['LoadState']=='loaded' and state['ActiveState'] in ('active','activating')):
  print('Synthetic case still running or not yet observable:',MODE); sys.exit(0)
 raise RuntimeError('case failed or uncertain; inspect the same unit and retained evidence')
group=Path('/sys/fs/cgroup/system.slice')/(unit+'.service')
if state['ControlGroup'] not in ('','/system.slice/'+unit+'.service'): raise RuntimeError('unexpected cgroup')
if group.exists() and dict(line.split() for line in (group/'cgroup.events').read_text().splitlines()).get('populated')!='0': raise RuntimeError('case still populated')
outputs={name:sha(root/name) for name in ('case-'+MODE+'.log','time-'+MODE+'.txt','cgroup-'+MODE+'.json')}
save(proof,{'schema':'fdec304-case-terminal/v1','phase':'complete','unit':unit,'state':state,'script_sha256':SCRIPT_SHA,'build_sha256':sha(build),'outputs':outputs}); sync()
if subprocess.run(['/usr/bin/systemctl','stop',unit+'.service'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30).returncode: raise RuntimeError('stop requires reconciliation')
intent.unlink(); sync(); print('Recorded synthetic CPU case:',MODE)
'''


def main():
    if len(sys.argv)!=3 or sys.argv[1] not in ('start','finish') or sys.argv[2] not in ('baseline','q8'):
        raise SystemExit('Usage: launch_test.py start|finish baseline|q8')
    digest=hashlib.sha256(SCRIPT.read_bytes()).hexdigest()
    if sys.argv[1]=='start':
        subprocess.run(['scp',str(SCRIPT),HOST+':'+ROOT+'/run_test_vps.sh'],check=True,timeout=120)
    source='ACTION='+repr(sys.argv[1])+'\nMODE='+repr(sys.argv[2])+'\nSCRIPT_SHA='+repr(digest)+'\n'+REMOTE
    result=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=15',HOST,'python3','-I','-B','-'],
                          input=source.encode(),timeout=60)
    raise SystemExit(result.returncode)


if __name__ == '__main__':
    main()
