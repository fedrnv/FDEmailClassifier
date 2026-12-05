#!/usr/bin/env python3
"""Independently verify every protected guard observation."""
import json
from pathlib import Path

ROOT=Path('/root/fdec279-private-v3-20261205')
roles=('provider_833','provider_1234','base_encoder')
expected=[(mode,fmt,role,'normal') for fmt in ('Q8','Q4') for role in roles for mode in ('default','private')]
expected += [('private','Q8','provider_833','wrong-role'),('private','Q8','base_encoder','wrong-role'),('private','Q8','provider_833','unknown')]
summary=json.loads((ROOT/'matrix-summary.json').read_bytes())
if len(summary)!=len(expected): raise RuntimeError('incomplete matrix')
counts={'default_denied':0,'private_valid':0,'marker_denied':0,'wrong_role_denied':0,'unknown_denied':0}
for values,record in zip(expected,summary,strict=True):
    mode,fmt,role,scenario=values
    if (record.get('mode'),record.get('format'),record.get('role'),record.get('scenario'),record.get('unit_exit'))!=(*values,0):
        raise RuntimeError('controller mismatch')
    path=ROOT/'cases'/f'{mode}-{fmt}-{role}-{scenario}.json'
    data=json.loads(path.read_bytes())
    if (data.get('mode'),data.get('format'),data.get('role'),data.get('scenario'))!=values or data.get('phase')!='complete':
        raise RuntimeError('case identity mismatch')
    if data.get('test_authority') is not True or data.get('real_mail') is not False or data.get('close_failed'):
        raise RuntimeError('case scope mismatch')
    if any(data.get('memory_events',{}).get(k,-1)!=0 for k in ('oom','oom_kill','max')):
        raise RuntimeError('memory limit event')
    if not isinstance(data.get('cgroup_peak_bytes'),int) or data['cgroup_peak_bytes']<=0:
        raise RuntimeError('invalid cgroup observation')
    observations=data.get('observations',[])
    wanted=2 if mode=='private' and scenario=='normal' else 1
    if len(observations)!=wanted or observations[0].get('input')!='safe': raise RuntimeError('observation count mismatch')
    first=observations[0]
    if mode=='private' and scenario=='normal':
        if first.get('outcome')!='schema_valid': raise RuntimeError('private case did not validate')
        counts['private_valid']+=1
        marker=observations[1]
        if marker.get('input')!='marker' or marker.get('outcome')!='error' or marker.get('error_type')!='ClassificationError':
            raise RuntimeError('marker not rejected')
        counts['marker_denied']+=1
    else:
        if first.get('outcome')!='error' or first.get('error_type')!='ClassificationError':
            raise RuntimeError('negative case not rejected')
        counts['default_denied' if mode=='default' else 'wrong_role_denied' if scenario=='wrong-role' else 'unknown_denied']+=1
if counts!={'default_denied':6,'private_valid':6,'marker_denied':6,'wrong_role_denied':2,'unknown_denied':1}:
    raise RuntimeError('unexpected aggregate')
target=ROOT/'aggregate-v1.json'
with target.open('x',encoding='ascii') as f: json.dump(counts,f,sort_keys=True,separators=(',',':'))
print('PASS: six standard denials, six private successes, six marker denials, two wrong-role denials and one unknown denial.')
