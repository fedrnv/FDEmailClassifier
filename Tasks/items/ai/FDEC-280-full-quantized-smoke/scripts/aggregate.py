#!/usr/bin/env python3
"""Recompute private paired aggregates without exposing individual cases."""
import json
import os
import stat
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT=Path('/root/fdec280-full-v4-20261205')
FORMATS=('F16','Q8','Q4')
GROUPS=('phishing','spam','ordinary')
HEADS=('spam','phishing','malware')
sys.dont_write_bytecode=True
if os.geteuid()!=0: raise RuntimeError('private root required')
for path in (Path('/root'),ROOT,ROOT/'cases'):
    info=path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700 or path.resolve(strict=True)!=path:
        raise RuntimeError('private output directory invalid')
if os.path.lexists(ROOT/'__pycache__'): raise RuntimeError('unexpected harness bytecode cache')
sys.path.insert(0,str(ROOT))
from full_case import PRIVATE, ROLES, WRAPPER_SHA, initial_save, normalized_sha, secure_output_directory, secure_runtime_package, sha
from run_cases import protected_file, summarize_case

def load(path):
    protected_file(path)
    return json.loads(path.read_bytes())

def validate_case(fmt,case,rows,corpus_sha,parse):
    if case.get('format')!=fmt or case.get('test_authority') is not True or case.get('real_mail') is not False or case.get('profile')!=list(ROLES):
        raise RuntimeError('case identity mismatch')
    if case.get('corpus_sha256') not in (None,corpus_sha): raise RuntimeError('case corpus mismatch')
    observations=case.get('observations')
    if not isinstance(observations,list) or len(observations)>24: raise RuntimeError('case inventory mismatch')
    valid={}; errors=set()
    for pos,obs in enumerate(observations):
        if not isinstance(obs,dict) or obs.get('index')!=pos or obs.get('group')!=rows[pos]['group']:
            raise RuntimeError('case observation mismatch')
        seconds=obs.get('seconds')
        if isinstance(seconds,bool) or not isinstance(seconds,(int,float)) or not 0<=seconds<=3600: raise RuntimeError('invalid timing')
        if obs.get('outcome')=='schema_valid':
            result=obs.get('result')
            if not isinstance(result,dict) or parse(json.dumps(result,separators=(',',':')))!=result:
                raise RuntimeError('invalid result')
            valid[pos]=(result,seconds)
        elif obs.get('outcome')=='error' and 'result' not in obs and isinstance(obs.get('error_type'),str): errors.add(pos)
        else: raise RuntimeError('invalid observation outcome')
    if observations and case.get('corpus_sha256')!=corpus_sha: raise RuntimeError('missing case corpus binding')
    return valid,errors

def aggregates(rows,cases,parse,corpus_sha):
    records={}
    for fmt in FORMATS:
        case=cases.get(fmt)
        valid,errors=validate_case(fmt,case,rows,corpus_sha,parse) if case is not None else ({},set())
        decisions={}
        for group in GROUPS:
            indexes=[r['index'] for r in rows if r['group']==group]
            decisions[group]={}
            for head in HEADS:
                counts=Counter(valid[i][0]['security'][head] for i in indexes if i in valid)
                decisions[group][head]={k:counts[k] for k in ('flagged','clear','unknown')}
            decisions[group]['errors']=sum(i in errors for i in indexes)
            decisions[group]['unrun']=sum(i not in errors and i not in valid for i in indexes)
        times=[v[1] for v in valid.values()]
        records[fmt]={'phase':case.get('phase') if case else 'no_result',
                      'failure_stage':case.get('failure_stage') if case else None,
                      'error_type':case.get('error_type') if case else None,
                      'close_failed':case.get('close_failed',False) if case else False,
                      'cgroup_metrics_unavailable':case.get('cgroup_metrics_unavailable',False) if case else None,
                      'schema_valid':len(valid),'errors':len(errors),'unrun':24-len(valid)-len(errors),
                      'median_request_seconds':round(statistics.median(times),3) if times else None,
                      'candidate_seconds':case.get('candidate_seconds') if case else None,
                      'startup_seconds':case.get('startup_seconds') if case else None,
                      'cgroup_peak_bytes':case.get('cgroup_peak_bytes') if case else None,
                      'process_peak_rss_bytes':case.get('process_peak_rss_bytes') if case else None,
                      'memory_events':case.get('memory_events') if case else None,
                      'decisions_by_intended_group':decisions}
        records[fmt]['_valid']=valid
    paired={}
    for fmt in ('Q8','Q4'):
        a=records['F16']['_valid']; b=records[fmt]['_valid']; common=sorted(set(a)&set(b))
        pairs=[(a[i][0],b[i][0]) for i in common]
        entry={'paired_schema_valid':len(common),'whole_result_equal':sum(x==y for x,y in pairs),
               'topic_set_equal':sum(set(x['topics'])==set(y['topics']) for x,y in pairs)}
        for field in ('status','priority','suggested_action'):
            entry[field+'_equal']=sum(x[field]==y[field] for x,y in pairs)
        entry['security_transitions']={}
        for head in HEADS:
            counts=Counter((x['security'][head],y['security'][head]) for x,y in pairs)
            entry['security_transitions'][head]={a+' -> '+b:counts[a,b] for a in ('flagged','clear','unknown') for b in ('flagged','clear','unknown')}
        entry['by_intended_group']={}
        for group in GROUPS:
            indexes=[i for i in common if rows[i]['group']==group]
            by_group={'paired_schema_valid':len(indexes),'security_transitions':{}}
            for head in HEADS:
                counts=Counter((a[i][0]['security'][head],b[i][0]['security'][head]) for i in indexes)
                by_group['security_transitions'][head]={x+' -> '+y:counts[x,y] for x in ('flagged','clear','unknown') for y in ('flagged','clear','unknown')}
            entry['by_intended_group'][group]=by_group
        paired[fmt]=entry
    for entry in records.values(): del entry['_valid']
    return {'formats':records,'paired_against_F16':paired}

def main():
    os.umask(0o077); secure_output_directory()
    before=load(ROOT/'verification-before-final.json'); after=load(ROOT/'verification-after.json')
    keys=('corpus_sha256','runtime_sha256','wrapper_raw_sha256','wrapper_normalized_sha256','manifest_sha256')
    if before.get('stage')!='before' or after.get('stage')!='after' or before.get('phase')!='complete' or after.get('phase')!='complete' or any(before.get(k)!=after.get(k) for k in keys):
        raise RuntimeError('attestation mismatch')
    package=secure_runtime_package(); wrapper=package/'fdemailclassifier/__init__.py'; ext=package/'fdemailclassifier/_native.so'
    manifests={fmt:sha(ROOT/('cache-'+fmt)/'manifest.bin') for fmt in FORMATS}
    if before['corpus_sha256']!=sha(ROOT/'corpus.json') or before['runtime_sha256']!=sha(ext) or before['wrapper_raw_sha256']!=sha(wrapper) or before['wrapper_normalized_sha256']!=normalized_sha(wrapper) or normalized_sha(wrapper)!=WRAPPER_SHA or before['manifest_sha256']!=manifests:
        raise RuntimeError('current inputs differ from attestations')
    summary=load(ROOT/'matrix-summary.json')
    if after.get('matrix_sha256')!=sha(ROOT/'matrix-summary.json') or summary.get('test_authority') is not True or summary.get('real_mail') is not False:
        raise RuntimeError('matrix binding mismatch')
    corpus=load(ROOT/'corpus.json'); rows=corpus.get('rows')
    if corpus.get('schema')!='fdec-artificial-safety-smoke/v1' or corpus.get('source')!='newly_invented' or not isinstance(rows,list) or len(rows)!=24 or [r.get('index') for r in rows]!=list(range(24)) or any(sum(r.get('group')==g for r in rows)!=8 for g in GROUPS):
        raise RuntimeError('corpus inventory mismatch')
    cases={}
    if not isinstance(after.get('case_sha256'),dict) or set(after['case_sha256'])!=set(FORMATS): raise RuntimeError('invalid case attestation')
    for fmt in FORMATS:
        path=ROOT/'cases'/(fmt+'.json'); digest=after.get('case_sha256',{}).get(fmt)
        if os.path.lexists(path):
            cases[fmt]=load(path)
            if sha(path)!=digest: raise RuntimeError('case binding mismatch')
        elif digest is not None: raise RuntimeError('missing case')
    sys.path.insert(0,str(package)); import fdemailclassifier as fdec
    if Path(fdec.__file__).resolve()!=wrapper.resolve() or Path(fdec._native.__file__).resolve()!=ext.resolve(): raise RuntimeError('unexpected validator')
    result=aggregates(rows,cases,fdec.parse_result,before['corpus_sha256'])
    controller_rows=summary.get('cases')
    if not isinstance(controller_rows,list) or len(controller_rows)>3: raise RuntimeError('invalid matrix inventory')
    if [row.get('format') for row in controller_rows]!=list(FORMATS[:len(controller_rows)]): raise RuntimeError('invalid matrix order')
    matrix_phase=summary.get('phase'); failed=False
    if matrix_phase in ('complete','completed_with_failures') and len(controller_rows)!=3: raise RuntimeError('incomplete final matrix')
    for i,fmt in enumerate(FORMATS):
        uncertain_next=(i==len(controller_rows) and matrix_phase not in ('complete','completed_with_failures','stopped_insufficient_headroom','stopped_after_preflight_failure'))
        started=fmt in cases or os.path.lexists(ROOT/'cases'/(fmt+'.stderr')) or uncertain_next
        result['formats'][fmt]['controller']={'phase':'not_recorded_reconciliation_required' if started else 'not_attempted'}
    for row in controller_rows:
        fmt=row['format']; case=cases.get(fmt); code=row.get('unit_exit')
        if isinstance(code,bool) or not isinstance(code,int): raise RuntimeError('invalid unit exit')
        if case is None:
            if row!={'format':fmt,'phase':'no_result','unit_exit':code}: raise RuntimeError('missing case mismatch')
            failed=True
        else:
            expected,case_failed=summarize_case(fmt,case,code)
            if expected!=row: raise RuntimeError('controller and case mismatch')
            failed=failed or case_failed
        result['formats'][fmt]['controller']=row
    if matrix_phase=='complete' and failed or matrix_phase=='completed_with_failures' and not failed:
        raise RuntimeError('matrix completion mismatch')
    result.update({'matrix_phase':summary.get('phase'),'scope':'24 newly invented cases; labels are author intentions, not independent truth',
                   'limitations':'No real-mail accuracy or safety claim; no visibility into general-route fallback; timings are single-host observations.'})
    initial_save(ROOT/'aggregate-v1.json',result)
    print('Independent aggregate computed in protected storage.')

if __name__=='__main__': main()
