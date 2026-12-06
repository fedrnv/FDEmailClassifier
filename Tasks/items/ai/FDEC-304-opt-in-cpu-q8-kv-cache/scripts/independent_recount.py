import errno,hashlib,json,math,os,re,socket,stat,sys
from pathlib import Path
R=Path('/root/fdec304-q8kv-v3-20261206'); unit='fdec304-v3-independent-review'
line=Path('/proc/self/cgroup').read_text().strip()
assert line=='0::/system.slice/'+unit+'.service'
group=Path('/sys/fs/cgroup')/line[4:]
assert int((group/'memory.max').read_text())<=9*1024**3 and int((group/'memory.swap.max').read_text())==0
q,p=map(int,(group/'cpu.max').read_text().split()); assert q<=2*p and int((group/'pids.max').read_text())<=128
assert os.stat('/proc/self/ns/net').st_ino!=os.stat('/proc/1/ns/net').st_ino
for family in (socket.AF_INET,socket.AF_INET6,socket.AF_UNIX,socket.AF_NETLINK,socket.AF_PACKET):
 for kind in (socket.SOCK_STREAM,socket.SOCK_DGRAM):
  try: s=socket.socket(family,kind)
  except OSError as e: assert e.errno in (errno.EPERM,errno.EACCES,errno.EAFNOSUPPORT)
  else: s.close(); raise ValueError('socket')
for fd in Path('/proc/self/fd').iterdir():
 try: assert not stat.S_ISSOCK(fd.stat().st_mode)
 except FileNotFoundError: pass
seen={}
def read(path):
 info=path.lstat()
 assert stat.S_ISREG(info.st_mode) and info.st_uid==0 and not stat.S_IMODE(info.st_mode)&0o077 and info.st_nlink==1 and path.resolve(strict=True)==path
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 with os.fdopen(fd,'rb') as f:
  s=os.fstat(f.fileno()); assert (s.st_dev,s.st_ino,s.st_size,s.st_nlink)==(info.st_dev,info.st_ino,info.st_size,1)
  data=f.read(); t=os.fstat(f.fileno()); assert (s.st_dev,s.st_ino,s.st_size,s.st_nlink)==(t.st_dev,t.st_ino,t.st_size,t.st_nlink)
 digest=hashlib.sha256(data).hexdigest()
 assert path not in seen or seen[path]==digest
 seen[path]=digest
 return data
def sha(data): return hashlib.sha256(data).hexdigest()
def load(path): return json.loads(read(path))
def quiet(name):
 unitpath=Path('/sys/fs/cgroup/system.slice')/(name+'.service')/'cgroup.events'
 if unitpath.exists(): assert dict(line.split() for line in unitpath.read_text().splitlines())['populated']=='0'
for mode in ('baseline','q8'):
 quiet('fdec304-v3-case-'+mode)
 assert not os.path.lexists(R/(mode+'-start-uncertain.json'))
build_data=read(R/'build-terminal.json'); build=json.loads(build_data)
fields=('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus')
done=('loaded','active','exited','success','1','0')
assert build['schema']=='fdec304-v3-build-terminal/v1' and build['phase']=='complete'
assert tuple(build['state'].get(k) for k in fields)==done
assert sha(read(R/'source-overlays-v2.json'))==build['overlays_sha256']
assert sha(read(R/'source.tar'))=='0a7de35be68ce1d9f368615a6e3f444b0ef9940c1ab1c17edddf32b280e71ab3'
for name,digest in build['scripts'].items(): assert sha(read(R/name))==digest
script_sha=sha(read(R/'run_test_v3.sh')); results={}
for mode in ('baseline','q8'):
 terminal=load(R/(mode+'-terminal.json'))
 assert terminal['schema']=='fdec304-v3-case-terminal/v1' and terminal['phase']=='complete' and terminal['unit']=='fdec304-v3-case-'+mode
 assert tuple(terminal['state'].get(k) for k in fields)==done
 assert terminal['state'].get('ControlGroup') in ('','/system.slice/fdec304-v3-case-'+mode+'.service')
 assert terminal['script_sha256']==script_sha and terminal['build_sha256']==sha(build_data)
 expected=['case-'+mode+'.log','time-'+mode+'.txt','cgroup-'+mode+'.json','case-'+mode+'.json','rejection-'+mode+'.log','no-kv-'+mode+'.log']
 assert set(terminal['outputs'])==set(expected)
 for name in expected: assert sha(read(R/name))==terminal['outputs'][name]
 for name in ('case-'+mode+'.log','rejection-'+mode+'.log','no-kv-'+mode+'.log'):
  text=read(R/name).decode()
  assert '1 passed; 0 failed' in text
  assert 'FAILED' not in text
 binary=Path(build['binaries'][mode]['path'])
 assert binary.is_relative_to(R/'target') and sha(read(binary))==build['binaries'][mode]['sha256']
 cargo=[json.loads(line) for line in read(R/('build-'+mode+'.jsonl')).splitlines()]
 dirs=[Path(x['out_dir']) for x in cargo if x.get('reason')=='build-script-executed' and 'fdemailclassifier-core' in x.get('package_id','')]
 assert len(dirs)==1
 cmake=read(dirs[0]/'fdec-native-build/CMakeCache.txt').decode()
 for key,val in (('FDEC_AVX2','ON'),('FDEC_CPU_Q8_KV_CACHE','ON' if mode=='q8' else 'OFF'),('FDEC_SHARED_LORA','ON'),('FDEC_SHARED_TEST_COUNTERS','ON'),('FDEC_SMALL_CPU_UBATCH','ON'),('GGML_CUDA','OFF')):
  assert cmake.count(key+':BOOL='+val+'\n')==1
 data=load(R/('case-'+mode+'.json'))
 assert set(data)=={'cases','noncausal_features'} and [x['tokens'] for x in data['cases']]==[512,513,700]
 for item in data['cases']:
  assert len(item['features'])==1024 and all(type(x) in (float,int) and math.isfinite(x) for x in item['features'])
  assert len(item['generations'])==2 and all(set(x)=={'bytes','finish_reason'} and type(x['bytes'])==list and x['finish_reason'] in ('EndOfSequence','TokenLimit') for x in item['generations'])
 assert len(data['noncausal_features'])==1024 and all(type(x) in (float,int) and math.isfinite(x) for x in data['noncausal_features'])
 cg=load(R/('cgroup-'+mode+'.json'))
 assert cg['group']=='/sys/fs/cgroup/system.slice/fdec304-v3-case-'+mode+'.service'
 assert all(cg['events'].get(k)==0 for k in ('oom','oom_kill','max'))
 timing=read(R/('time-'+mode+'.txt')).decode()
 m=re.search(r'Maximum resident set size \(kbytes\):\s*(\d+)',timing); assert m
 results[mode]={'data':data,'rss_kib':int(m.group(1)),'cgroup_peak_bytes':cg['peak_bytes']}
a,b=results['baseline']['data'],results['q8']['data']
deltas=[abs(x-y) for xrow,yrow in zip(a['cases'],b['cases']) for x,y in zip(xrow['features'],yrow['features'])]
noncausal=[abs(x-y) for x,y in zip(a['noncausal_features'],b['noncausal_features'])]
assert len(deltas)==3072 and len(noncausal)==1024
byte_matches=sum(g1['bytes']==g2['bytes'] for x,y in zip(a['cases'],b['cases']) for g1,g2 in zip(x['generations'],y['generations']))
finish_matches=sum(g1['finish_reason']==g2['finish_reason'] for x,y in zip(a['cases'],b['cases']) for g1,g2 in zip(x['generations'],y['generations']))
assert byte_matches<=6 and finish_matches<=6
for path,digest in list(seen.items()): assert sha(read(path))==digest
for mode in ('baseline','q8'): quiet('fdec304-v3-case-'+mode)
assert all(int(dict(line.split() for line in (group/'memory.events').read_text().splitlines()).get(k,'-1'))==0 for k in ('oom','oom_kill','max'))
out={'schema':'fdec304-v3-independent/v1','phase':'complete','causal_feature_max_abs':max(deltas),'causal_feature_mean_abs':sum(deltas)/len(deltas),'noncausal_feature_max_abs':max(noncausal),'noncausal_feature_mean_abs':sum(noncausal)/len(noncausal),'generation_bytes_equal':byte_matches,'generation_finish_equal':finish_matches,'generation_pairs':6,'baseline_rss_kib':results['baseline']['rss_kib'],'q8_rss_kib':results['q8']['rss_kib'],'baseline_cgroup_peak_bytes':results['baseline']['cgroup_peak_bytes'],'q8_cgroup_peak_bytes':results['q8']['cgroup_peak_bytes']}
fd=os.open(R/'independent-v3.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,'w') as f: json.dump(out,f,sort_keys=True,separators=(',',':')); f.flush(); os.fsync(f.fileno())
