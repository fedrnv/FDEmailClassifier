#!/usr/bin/env python3
"""Validate protected paired observations without publishing individual outputs."""
import json
import math
from pathlib import Path

ROOT=Path('/root/fdec278-cpu-v2-20261205')

def load(mode):
    value=json.loads((ROOT/('case-'+mode+'.json')).read_bytes())
    if value.get('mode')!=mode or value.get('phase')!='complete' or value.get('profile')!=['provider_833']:
        raise RuntimeError('missing or incomplete case')
    if value.get('test_authority') is not True or value.get('real_mail') is not False or value.get('close_failed'):
        raise RuntimeError('unexpected case scope')
    if len(value.get('requests',[]))!=2 or [r.get('index') for r in value['requests']] != [0,1]:
        raise RuntimeError('request observations incomplete')
    for key in ('candidate_seconds','startup_seconds'):
        if not isinstance(value.get(key),(int,float)) or not math.isfinite(value[key]) or value[key]<0:
            raise RuntimeError('invalid phase timing')
    for key in ('cgroup_peak_bytes','process_peak_rss_bytes','snapshot_budget_bytes'):
        if not isinstance(value.get(key),int) or value[key]<=0:
            raise RuntimeError('invalid memory measurement')
    if any(value.get('memory_events',{}).get(k,-1)!=0 for k in ('oom','oom_kill','max')):
        raise RuntimeError('resource limit hit')
    for row in value['requests']:
        if row.get('outcome') not in ('schema_valid','error') or not isinstance(row.get('seconds'),(int,float)) or not math.isfinite(row['seconds']) or row['seconds']<0:
            raise RuntimeError('invalid request observation')
        if row['outcome']=='error' and not isinstance(row.get('error_type'),str):
            raise RuntimeError('missing error type')
    return value

base,fast=load('baseline'),load('avx2')
if base.get('inputs_sha256') != fast.get('inputs_sha256') or base.get('snapshot_budget_bytes') != fast.get('snapshot_budget_bytes'):
    raise RuntimeError('cases do not use identical inputs or profile')
lines=['| Observation | Baseline | AVX2 |', '| --- | ---: | ---: |']
for i in range(2):
    a,b=base['requests'][i],fast['requests'][i]
    af=f"{a['seconds']:.3f} s ({a['outcome']})"
    bf=f"{b['seconds']:.3f} s ({b['outcome']})"
    lines.append(f'| Artificial request {i+1} | {af} | {bf} |')
for key,label,scale,suffix in (('candidate_seconds','Candidate preparation',1,'s'),
                               ('startup_seconds','Runtime startup',1,'s'),
                               ('cgroup_peak_bytes','Cgroup peak',1024**2,'MiB'),
                               ('process_peak_rss_bytes','Process peak RSS',1024**2,'MiB')):
    lines.append(f"| {label} | {base[key]/scale:.3f} {suffix} | {fast[key]/scale:.3f} {suffix} |")
for mode,value in (('baseline',base),('avx2',fast)):
    good=sum(row['outcome']=='schema_valid' for row in value['requests'])
    classified=sum(row.get('status')=='classified' for row in value['requests'])
    lines.append(f"\n{mode}: {good}/2 schema-valid; {classified}/2 classified status.")
    errors=[row.get('error_type') for row in value['requests'] if row['outcome']=='error']
    if errors: lines.append('Errors: '+', '.join(errors)+'.')
target=ROOT/'aggregate-v1.md'
with target.open('x',encoding='utf-8') as f: f.write('\n'.join(lines)+'\n')
print('Validated both private observations and wrote aggregate-v1.md.')
