#!/usr/bin/env python3
"""Check token evidence rejection and paired transition accounting."""
import copy
import os
import stat
import sys
from pathlib import Path
BASE=Path('/root/fdec282-microbatch-20261205')
for path in (Path('/root'),BASE):
    m=path.lstat()
    if not stat.S_ISDIR(m.st_mode) or m.st_uid!=0 or stat.S_IMODE(m.st_mode)!=0o700 or path.resolve(strict=True)!=path:
        raise RuntimeError('invalid private directory')
if os.path.lexists(BASE/'__pycache__'): raise RuntimeError('unexpected bytecode cache')
sys.path.insert(0,str(BASE)); from aggregate import compare, validate_token_counts

good={fmt:{'provider_833':513,'provider_1234':1536,'base_encoder':2048} for fmt in ('F16','Q8','Q4')}
validate_token_counts(good)
bad=[]
entry=copy.deepcopy(good); del entry['Q4']['base_encoder']; bad.append(entry)
for value in (True,512,1537,'700'):
    entry=copy.deepcopy(good); entry['F16']['provider_833']=value; bad.append(entry)
entry=copy.deepcopy(good); entry['Q8']['base_encoder']=2049; bad.append(entry)
for entry in bad:
    try: validate_token_counts(entry)
    except RuntimeError: pass
    else: raise AssertionError('invalid token evidence accepted')
def result(spam):
    return {'status':'classified','topics':['work'],'priority':'normal','suggested_action':'review',
            'security':{'spam':spam,'phishing':'unknown','malware':'unknown'}}
a=[{'result':result('unknown')},{'result':result('clear')}]
b=[{'result':result('clear')},{'result':result('clear')}]
out=compare(a,b)
assert out['paired']==2 and out['whole_result_equal']==1
assert out['security_transitions']['spam']['unknown -> clear']==1
try: compare(a,b[:1])
except RuntimeError: pass
else: raise AssertionError('unpaired cases accepted')
print('PASS: token evidence boundaries and paired transition accounting.')
