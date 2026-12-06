import os,json,pathlib,hashlib,stat,socket,errno,re,statistics,sys
from collections import Counter
R=pathlib.Path('/root/fdec302-selected-adaptive-20261206')
line=pathlib.Path('/proc/self/cgroup').read_text().strip()
assert line=='0::/system.slice/fdec302-independent-review.service'
group=pathlib.Path('/sys/fs/cgroup')/line[4:]
assert int((group/'memory.max').read_text())==9*1024**3 and int((group/'memory.swap.max').read_text())==0
q,p=map(int,(group/'cpu.max').read_text().split()); assert q<=2*p and int((group/'pids.max').read_text())<=128
assert os.stat('/proc/self/ns/net').st_ino!=os.stat('/proc/1/ns/net').st_ino
for family in (socket.AF_INET,socket.AF_INET6,socket.AF_UNIX,socket.AF_NETLINK,socket.AF_PACKET):
 for kind in (socket.SOCK_STREAM,socket.SOCK_DGRAM):
  try: s=socket.socket(family,kind)
  except OSError as e: assert e.errno in (errno.EPERM,errno.EACCES,errno.EAFNOSUPPORT)
  else: s.close(); raise ValueError('socket')
for fd in pathlib.Path('/proc/self/fd').iterdir():
 try: assert not stat.S_ISSOCK(fd.stat().st_mode)
 except FileNotFoundError: pass
def sha(p):
 with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def load(p): return json.loads(p.read_bytes())
manifest=load(R/'code-sha256.json')
assert sha(R/'code-sha256.json')=='ada68c6841d5b9e3143145fb8ba0930bbaa3ef0bb49be18e5cc8759d60c9b82e'
for k,v in manifest.items(): assert sha(R/k)==v
assert sha(R/'source.tar')=='100cbab31bcdd2dcfc6c41758a3a24911e46a872b6a0be5a0486df0b21a7af24'
source=R/'source'; h=hashlib.sha256(b'fdec302-private-source-tree/v1\0')
for path in sorted(source.rglob('*'),key=lambda p:p.relative_to(source).as_posix()):
 rel=path.relative_to(source).as_posix().encode(); info=path.lstat()
 assert info.st_uid==0 and not (stat.S_IMODE(info.st_mode)&0o077)
 if stat.S_ISDIR(info.st_mode): h.update(b'D'+len(rel).to_bytes(4,'big')+rel)
 elif stat.S_ISREG(info.st_mode):
  assert info.st_nlink==1; h.update(b'F'+len(rel).to_bytes(4,'big')+rel+info.st_size.to_bytes(8,'big'))
  with path.open('rb') as f: h.update(hashlib.file_digest(f,'sha256').digest())
 else: raise ValueError('source')
prep=load(R/'preparation.json')
assert prep['source_tree_sha256']==h.hexdigest() and prep['source_commit']=='166158513b8f2690fc7f92438d12a59464810aba'
for stage in ['prepare','build','technical','deny','small','large','adaptive','long','aggregate']:
 proof=load(R/(stage+'-terminal.json'))
 artifact=R/('preparation.json' if stage=='prepare' else 'build.json' if stage=='build' else 'aggregate.json' if stage=='aggregate' else stage+'-case.json')
 assert proof['stage']==stage and proof['unit']=='fdec302-'+stage and proof['phase']=='complete'
 assert [proof['state'].get(k) for k in ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus')]==['loaded','active','exited','success','1','0']
 assert proof['artifact_sha256']==sha(artifact) and proof['code_sha256']==sha(R/'code-sha256.json')
 cg=pathlib.Path('/sys/fs/cgroup/system.slice')/('fdec302-'+stage+'.service')/'cgroup.events'
 if cg.exists(): assert dict(x.split() for x in cg.read_text().splitlines())['populated']=='0'
 assert not (R/(stage+'-start-uncertain.json')).exists()
build=load(R/'build.json'); agg=load(R/'aggregate.json')
for mode in ('default','private'):
 b=build['builds'][mode]
 assert sha(pathlib.Path(b['binary']))==b['sha256'] and sha(R/(mode+'-build.log'))==b['log_sha256']
assert sha(pathlib.Path(build['normal']['path']))==build['normal']['sha256']
parser=R/'strict-parser'
assert sha(parser/'fdemailclassifier/__init__.py')=='051668acdd1adfc14fe1ea0fa9159d7f914fa9a11bbf8f9f7c42fbe061d94b9a'
assert sha(parser/'fdemailclassifier/_native.so')=='142f60f9cda494ea162a4999709e5f6e97481bee69a62ed024ccb21e3a7f34a9'
sys.path.insert(0,str(parser)); import fdemailclassifier as fdec
corpus=load(R/'corpus.json')['rows']; data={}
for mode in ('technical','deny','small','large','adaptive','long'):
 case=load(R/(mode+'-case.json')); out=R/('case-'+mode)/'results.jsonl'; log=R/(mode+'-case.log')
 assert sha(out)==case['output_sha256'] and sha(log)==case['log_sha256'] and case['build_sha256']==sha(R/'build.json')
 assert case['binary_sha256']==build['builds']['default' if mode=='deny' else 'private']['sha256']
 assert all(case['memory_events'].get(x)==0 for x in ('max','oom','oom_kill'))
 rows=[json.loads(x) for x in out.read_text().splitlines()]
 ids=list(range(24)) if mode in ('small','large') else [24] if mode in ('adaptive','long') else [0]
 assert rows[0]['stub'] is False and rows[0]['mask']==7 and rows[0]['threads']==2
 assert rows[0]['context']==(1280 if mode in ('small','adaptive') else 2048)
 assert [x['index'] for x in rows[1:-1]]==ids and rows[-1]['snapshot_released']
 assert all(x['group']==corpus[x['index']]['group'] for x in rows[1:-1])
 pieces=re.split(r'FDEC302 request index=(\d+)\s*',log.read_text())
 assert [int(pieces[i]) for i in range(1,len(pieces),2)]==ids
 traces={int(pieces[i]):pieces[i+1] for i in range(1,len(pieces),2)}
 valid={x['index']:x['result'] for x in rows[1:-1] if x['outcome']=='schema_valid'}
 assert all(fdec.parse_result(json.dumps(v,separators=(',',':')))==v for v in valid.values())
 assert len(valid)==agg['runs'][mode]['valid'] and len(ids)-len(valid)==agg['runs'][mode]['errors']
 assert statistics.median(x['seconds'] for x in rows[1:-1])==agg['runs'][mode]['median_seconds']
 assert case['metrics']['child_peak_rss_bytes']==agg['runs'][mode]['child_peak_rss_bytes']
 assert case['cgroup_peak_bytes']==agg['runs'][mode]['cgroup_peak_bytes']
 for x in rows[1:-1]:
  t=traces[x['index']]
  assert len(re.findall(r'FDEC302 decode role=[01] kind=general status=',t))==x['native_decode_calls']
  if x['outcome']=='schema_valid':
   segment=t.split('FDEC302 phase=retry_begin context=2048')[-1] if mode=='adaptive' else t
   for role in (0,1):
    assert re.search(fr'FDEC302 decode role={role} kind=general status=0',segment)
    assert re.search(fr'FDEC302 role={role} kind=general outcome=UncalibratedModel status=Classified attempts=1',segment)
    assert len(re.findall(fr'FDEC302 guard role={role} general=1 tokens=[1-9]\d*',segment))==2
   assert re.search(r'FDEC302 decode role=2 kind=security status=0',segment)
   assert 'FDEC302 role=2 kind=security outcome=ok' in segment
 data[mode]=(valid,traces,rows)
assert 'FDEC302 role=0 kind=general outcome=error status=backend attempts=0' in data['deny'][1][0]
assert 'FDEC302 guard role=' not in data['deny'][1][0]
small,large=data['small'][0],data['large'][0]; pairs=sorted(small.keys() & large.keys()); comp=agg['short_comparison']
assert len(pairs)==comp['paired']==24 and sum(small[i]==large[i] for i in pairs)==comp['full_equal']
for field,key in [('status','status_equal'),('priority','priority_equal'),('suggested_action','suggested_action_equal')]:
 assert sum(small[i][field]==large[i][field] for i in pairs)==comp[key]
assert sum(set(small[i]['topics'])==set(large[i]['topics']) for i in pairs)==comp['topics_equal']
for head in ('spam','phishing','malware'):
 assert sum(small[i]['security'][head]==large[i]['security'][head] for i in pairs)==comp['security_equal'][head]
 count=Counter((small[i]['security'][head],large[i]['security'][head]) for i in pairs)
 assert all(count[(a,b)]==v for key,v in comp['security_transitions'][head].items() for a,b in [key.split(' -> ')])
assert data['adaptive'][0][24]==data['long'][0][24] and agg['long_comparison']['full_equal']
t=data['adaptive'][1][24]
assert re.findall(r'FDEC302 phase=(\w+)',t)==['first_begin','first_end','large_open_begin','large_open_done','retry_begin','retry_end','restore_begin','restore_done']
assert 'context_error=true' in t and re.search(r'FDEC302 role=0 kind=general outcome=error status=context attempts=0',t)
for stage,owner in [('large_open_begin','0'),('large_open_done','1'),('restore_begin','0'),('restore_done','1')]:
 assert re.search(fr'FDEC302 phase={stage} owners={owner}\b',t)
for mode,want in [('small',0.937),('large',0.997),('adaptive',0.920),('long',1.021)]:
 assert round(data[mode][2][0]['startup_seconds'],3)==want
assert sha(R/'technical-boundary.log')==load(R/'technical-case.json')['technical_log_sha256']
assert '9 passed; 0 failed' in (R/'technical-boundary.log').read_text()
assert all(int(dict(x.split() for x in (group/'memory.events').read_text().splitlines()).get(k,'-1'))==0 for k in ('oom','oom_kill','max'))
