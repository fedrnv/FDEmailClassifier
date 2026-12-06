#!/usr/bin/env python3
"""Compute protected baseline-versus-small aggregates without individual data."""
import hashlib
import json
import os
import stat
import statistics
import subprocess
import sys
from collections import Counter
from pathlib import Path
BASE=Path('/root/fdec282-microbatch-20261205')
OLD=Path('/root/fdec280-full-v4-20261205')
FORMATS=('F16','Q8','Q4')
HEADS=('spam','phishing','malware')
STATES=('clear','flagged','unknown')

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def load(path):
    m=path.lstat()
    if not stat.S_ISREG(m.st_mode) or m.st_uid!=0 or stat.S_IMODE(m.st_mode)&0o077: raise RuntimeError('invalid private file')
    return json.loads(path.read_bytes())
def directory(path):
    m=path.lstat()
    if not stat.S_ISDIR(m.st_mode) or m.st_uid!=0 or stat.S_IMODE(m.st_mode)!=0o700 or path.resolve(strict=True)!=path: raise RuntimeError('invalid private directory')
def save(path,value):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f: f.write((json.dumps(value,sort_keys=True)+'\n').encode('ascii'))
def checked_root(root,expected_rows):
    directory(root); directory(root/'cases')
    before=load(root/'verification-before-final.json'); after=load(root/'verification-after.json')
    if before.get('stage')!='before' or after.get('stage')!='after' or before.get('phase')!='complete' or after.get('phase')!='complete':
        raise RuntimeError('verification incomplete')
    for key in ('corpus_sha256','runtime_sha256','wrapper_raw_sha256','wrapper_normalized_sha256','manifest_sha256'):
        if before.get(key)!=after.get(key): raise RuntimeError('verification mismatch')
    corpus=load(root/'corpus.json'); rows=corpus.get('rows')
    if corpus.get('source')!='newly_invented' or corpus.get('schema')!='fdec-artificial-safety-smoke/v1' or not isinstance(rows,list) or len(rows)!=expected_rows or [r.get('index') for r in rows]!=list(range(expected_rows)):
        raise RuntimeError('invalid corpus')
    if sha(root/'corpus.json')!=before['corpus_sha256'] or sha(root/'matrix-summary.json')!=after['matrix_sha256']:
        raise RuntimeError('corpus or matrix changed')
    matrix=load(root/'matrix-summary.json')
    if matrix.get('phase')!='complete' or matrix.get('real_mail') is not False or matrix.get('test_authority') is not True: raise RuntimeError('matrix incomplete')
    controller=matrix.get('cases')
    if not isinstance(controller,list) or [c.get('format') for c in controller]!=list(FORMATS): raise RuntimeError('matrix inventory mismatch')
    cases={}
    for fmt,control in zip(FORMATS,controller):
        path=root/'cases'/(fmt+'.json'); case=load(path)
        if sha(path)!=after.get('case_sha256',{}).get(fmt) or case.get('format')!=fmt or case.get('phase')!='complete' or case.get('real_mail') is not False or case.get('test_authority') is not True or case.get('profile')!=['provider_833','provider_1234','base_encoder'] or case.get('corpus_sha256')!=before['corpus_sha256']:
            raise RuntimeError('case binding mismatch')
        obs=case.get('observations')
        if not isinstance(obs,list) or len(obs)!=expected_rows or any(o.get('index')!=i or o.get('group')!=rows[i].get('group') or o.get('outcome')!='schema_valid' or not isinstance(o.get('result'),dict) for i,o in enumerate(obs)):
            raise RuntimeError('case observations incomplete')
        events=case.get('memory_events',{})
        if case.get('close_failed') or case.get('cgroup_metrics_unavailable') or any(events.get(k,-1)!=0 for k in ('oom','oom_kill','max')) or not isinstance(case.get('cgroup_peak_bytes'),int) or case['cgroup_peak_bytes']<=0:
            raise RuntimeError('invalid resource evidence')
        if control.get('phase')!='complete' or control.get('unit_exit')!=0 or control.get('observations')!=expected_rows or control.get('schema_valid')!=expected_rows or control.get('errors')!=0 or control.get('memory_metrics_ok') is not True or control.get('memory_max_events')!=0:
            raise RuntimeError('controller mismatch')
        cases[fmt]=case
    return before,rows,cases
def metrics(case):
    seconds=[o.get('seconds') for o in case['observations']]
    if any(isinstance(x,bool) or not isinstance(x,(int,float)) or not 0<=x<=3600 for x in seconds): raise RuntimeError('invalid timing')
    return {'cgroup_peak_bytes':case['cgroup_peak_bytes'],'process_peak_rss_bytes':case.get('process_peak_rss_bytes'),
            'candidate_seconds':case.get('candidate_seconds'),'startup_seconds':case.get('startup_seconds'),
            'median_request_seconds':round(statistics.median(seconds),3)}
def compare(a,b):
    if len(a)!=len(b): raise RuntimeError('unpaired cases')
    pairs=[(x['result'],y['result']) for x,y in zip(a,b)]
    out={'paired':len(pairs),'whole_result_equal':sum(x==y for x,y in pairs),
         'topic_set_equal':sum(set(x['topics'])==set(y['topics']) for x,y in pairs)}
    for key in ('status','priority','suggested_action'): out[key+'_equal']=sum(x[key]==y[key] for x,y in pairs)
    out['security_transitions']={}
    for head in HEADS:
        counts=Counter((x['security'][head],y['security'][head]) for x,y in pairs)
        if any(x not in STATES or y not in STATES for x,y in counts): raise RuntimeError('invalid security decision')
        out['security_transitions'][head]={x+' -> '+y:counts[x,y] for x in STATES for y in STATES}
    return out
def validate_token_counts(counts):
    if not isinstance(counts,dict) or set(counts)!=set(FORMATS): raise RuntimeError('token inventory mismatch')
    for roles in counts.values():
        if not isinstance(roles,dict) or set(roles)!=set(('provider_833','provider_1234','base_encoder')): raise RuntimeError('token role mismatch')
        for role,count in roles.items():
            if isinstance(count,bool) or not isinstance(count,int) or not 512<count<=2048 or (role!='base_encoder' and count+512>2048):
                raise RuntimeError('invalid token count')
def main():
    os.umask(0o077)
    if os.geteuid()!=0: raise RuntimeError('private root required')
    for path in (Path('/root'),BASE,OLD): directory(path)
    if os.path.lexists(BASE/'__pycache__'): raise RuntimeError('unexpected bytecode cache')
    for script in ('verify_runtime.py','verify_harness.py'):
        subprocess.run(['/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8','/usr/bin/python3','-I','-B',str(BASE/script)],stdin=subprocess.DEVNULL,check=True)
    progress=load(BASE/'comparison-progress.json')
    if progress.get('phase')!='complete' or progress.get('real_mail') is not False or [(x.get('mode'),x.get('phase')) for x in progress.get('modes',[])]!=[(x,'complete') for x in ('long-baseline','long-small','short-small')]:
        raise RuntimeError('comparison incomplete')
    bb=load(BASE/'build-before.json'); ba=load(BASE/'build-after.json')
    tb=load(BASE/'token-build-before.json'); ta=load(BASE/'token-build-after.json')
    for before,after in ((bb,ba),(tb,ta)):
        if before.get('stage')!='before' or after.get('stage')!='after' or before.get('phase')!='complete' or {k:v for k,v in before.items() if k!='stage'}!={k:v for k,v in after.items() if k!='stage'}:
            raise RuntimeError('build verification mismatch')
    baseline,short_rows,base_cases=checked_root(OLD,24)
    short,small_rows,small_cases=checked_root(BASE/'compare-short-small',24)
    lb,long_rows,long_base=checked_root(BASE/'compare-long-baseline',1)
    ls,long_small_rows,long_small=checked_root(BASE/'compare-long-small',1)
    if baseline['corpus_sha256']!=short['corpus_sha256'] or lb['corpus_sha256']!=ls['corpus_sha256'] or short_rows!=small_rows or long_rows!=long_small_rows:
        raise RuntimeError('unpaired corpora')
    if baseline['manifest_sha256']!=short['manifest_sha256'] or lb['manifest_sha256']!=ls['manifest_sha256'] or baseline['manifest_sha256']!=lb['manifest_sha256']:
        raise RuntimeError('unpaired manifests')
    if baseline['runtime_sha256']!=bb['baseline_sha256'] or lb['runtime_sha256']!=bb['baseline_sha256'] or short['runtime_sha256']!=bb['small_sha256'] or ls['runtime_sha256']!=bb['small_sha256']:
        raise RuntimeError('runtime build binding mismatch')
    package=BASE/'runtime-small/pkg-private'; module=package/'fdemailclassifier'
    directory(BASE/'runtime-small'); directory(package); directory(module)
    if os.path.lexists(module/'__pycache__'): raise RuntimeError('unexpected runtime bytecode')
    extension=module/'_native.so'; wrapper=module/'__init__.py'
    if sha(extension)!=bb['small_sha256']: raise RuntimeError('validator runtime mismatch')
    sys.path.insert(0,str(package)); import fdemailclassifier as fdec
    if Path(fdec.__file__).resolve()!=wrapper or Path(fdec._native.__file__).resolve()!=extension:
        raise RuntimeError('unexpected validator runtime')
    for collection in (base_cases,small_cases,long_base,long_small):
        for case in collection.values():
            for obs in case['observations']:
                value=obs['result']
                if fdec.parse_result(json.dumps(value,separators=(',',':')))!=value: raise RuntimeError('strict schema mismatch')
    token=load(BASE/'token-counts.json')
    if token.get('phase')!='complete' or token.get('corpus_sha256')!=lb['corpus_sha256'] or sha(BASE/'token-counts.json')!=progress.get('token_report_sha256'):
        raise RuntimeError('token evidence mismatch')
    counts=token.get('counts',{})
    validate_token_counts(counts)
    result={'phase':'complete','real_mail':False,'short':{},'long':{},'long_token_counts':counts,
            'limits':'One VPS observation per case; cache state was not controlled. Wire agreement does not prove equal features, logits, quality or real-mail safety.'}
    for fmt in FORMATS:
        for label,a,b in (('short',base_cases[fmt],small_cases[fmt]),('long',long_base[fmt],long_small[fmt])):
            result[label][fmt]={'baseline':metrics(a),'small':metrics(b),'comparison':compare(a['observations'],b['observations'])}
    save(BASE/'comparison-aggregate.json',result)
    print('Private baseline and small-microbatch aggregates computed.')
if __name__=='__main__': main()
