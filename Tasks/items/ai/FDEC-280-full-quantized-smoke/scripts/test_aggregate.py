#!/usr/bin/env python3
"""Exercise matched counts and rejection of malformed observations."""
import json
import os
import stat
import sys
from pathlib import Path
ROOT=Path('/root/fdec280-full-v4-20261205')
if os.geteuid()!=0: raise RuntimeError('private root required')
for path in (Path('/root'),ROOT,ROOT/'cases'):
    info=path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700 or path.resolve(strict=True)!=path:
        raise RuntimeError('private output directory invalid')
if os.path.lexists(ROOT/'__pycache__'): raise RuntimeError('unexpected harness bytecode cache')
sys.path.insert(0,str(ROOT))
from aggregate import ROLES, aggregates

rows=[{'index':i,'group':('phishing','spam','ordinary')[i//8]} for i in range(24)]
def result(spam,phishing):
    return {'schema_version':'1','status':'classified','topics':['work'],'priority':'normal',
            'security':{'spam':spam,'phishing':phishing,'malware':'unknown'},'suggested_action':'review'}
def case(fmt,observations):
    return {'format':fmt,'phase':'complete','test_authority':True,'real_mail':False,
            'profile':list(ROLES),'corpus_sha256':'test','observations':observations}
def obs(i,value): return {'index':i,'group':rows[i]['group'],'outcome':'schema_valid','result':value,'seconds':1.0}
def parse(raw): return json.loads(raw)
baseline=case('F16',[obs(0,result('unknown','flagged')),obs(1,result('clear','unknown')),
                     {'index':2,'group':'phishing','outcome':'error','error_type':'TimeoutError','seconds':1.0}])
quantized=case('Q4',[obs(0,result('clear','clear')),obs(1,result('clear','unknown'))])
out=aggregates(rows,{'F16':baseline,'Q4':quantized},parse,'test')
assert out['formats']['F16']['schema_valid']==2 and out['formats']['F16']['errors']==1 and out['formats']['F16']['unrun']==21
assert out['formats']['Q8']['unrun']==24 and out['formats']['Q8']['phase']=='no_result'
assert out['formats']['F16']['decisions_by_intended_group']['phishing']['errors']==1
q=out['paired_against_F16']['Q4']
assert q['paired_schema_valid']==2 and q['whole_result_equal']==1
assert q['security_transitions']['spam']['unknown -> clear']==1
assert q['security_transitions']['phishing']['flagged -> clear']==1
assert q['by_intended_group']['phishing']['security_transitions']['phishing']['flagged -> clear']==1
assert q['by_intended_group']['ordinary']['paired_schema_valid']==0
bad=case('F16',[obs(1,result('unknown','unknown'))])
try: aggregates(rows,{'F16':bad},parse,'test')
except RuntimeError: pass
else: raise AssertionError('out-of-order case accepted')
bad=case('F16',[dict(obs(0,result('unknown','unknown')),outcome='error',error_type='TimeoutError')])
try: aggregates(rows,{'F16':bad},parse,'test')
except RuntimeError: pass
else: raise AssertionError('error containing result accepted')
print('PASS: paired transitions, errors, unrun cases and malformed observations.')
