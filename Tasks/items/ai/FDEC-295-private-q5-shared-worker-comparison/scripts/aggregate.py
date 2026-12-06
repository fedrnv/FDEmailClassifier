#!/usr/bin/env python3
"""Recount protected Q5/Q8 worker cases without exposing individual records."""
import hashlib
import json
import math
import os
import stat
import statistics
import sys
import types
from collections import Counter
from pathlib import Path

ROOT=Path('/root/fdec295-q5-worker-20261206')
OLD=Path('/root/fdec294-q8-worker-20261206')
RUNNER_SHA='c898f27597a9c7019a7a1964062e197805a18da36c52ad0bf9fb62ab44b91f53'
CONTROLLER_SHA='8db68c11b61c5370d95dd723b8f1b7e44b9e1703b66910ed78e1742bd6a2f063'
OLD_RUNNER_SHA='774067e5885bc730660624fea58f89480ab9f5cca93a3478f6112280ca02b79d'
GROUPS=('ordinary','spam','phishing'); HEADS=('spam','phishing','malware'); DECISIONS=('flagged','clear','unknown')
TOPICS=frozenset(('work','personal','finance','shopping','travel','social','newsletters','marketing','education','health','legal','other'))
SEEN={}

def sha(path):
    with path.open('rb') as file: return hashlib.file_digest(file,'sha256').hexdigest()

def private(path,directory=False):
    info=path.lstat(); kind=stat.S_ISDIR if directory else stat.S_ISREG
    if (not kind(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077
            or path.resolve(strict=True)!=path or (not directory and info.st_nlink!=1)):
        raise RuntimeError('invalid private aggregate object')

def read(path):
    private(path); fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as file:
        info=os.fstat(file.fileno()); data=file.read()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_nlink!=1: raise RuntimeError('invalid aggregate input')
    digest=hashlib.sha256(data).hexdigest()
    if path in SEEN and SEEN[path]!=digest: raise RuntimeError('aggregate input changed')
    SEEN[path]=digest
    return data

def load(path): return json.loads(read(path))

def bind(path):
    private(path); digest=sha(path)
    if path in SEEN and SEEN[path]!=digest: raise RuntimeError('aggregate input changed')
    SEEN[path]=digest
    return digest

def number(value,positive=False):
    return type(value) in (int,float) and math.isfinite(value) and (value>0 if positive else value>=0)

def validate(value):
    if not isinstance(value,dict) or set(value)!={'schema_version','status','topics','priority','security','suggested_action'}:
        raise RuntimeError('invalid classification')
    topics=value['topics']; security=value['security']
    if (value['schema_version']!='1' or value['status'] not in ('classified','unknown','abstained')
            or type(topics) is not list or len(topics)>12 or any(type(t) is not str or t not in TOPICS for t in topics)
            or len(set(topics))!=len(topics) or value['priority'] not in ('unknown','low','normal','high','urgent')
            or value['suggested_action'] not in ('none','review','reply','archive')
            or not isinstance(security,dict) or set(security)!=set(HEADS) or any(security[h] not in DECISIONS for h in HEADS)
            or value['status']=='classified' and not topics
            or value['status']!='classified' and (topics or value['priority']!='unknown' or value['suggested_action']!='review')):
        raise RuntimeError('invalid classification')
    return value

def terminal(proof,unit):
    state=proof.get('state',{})
    if (proof.get('phase')!='complete' or proof.get('unit')!=unit
            or tuple(state.get(k) for k in ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus'))
                !=('loaded','active','exited','success','1','0')
            or state.get('ControlGroup') not in ('','/system.slice/'+unit+'.service')):
        raise RuntimeError('worker terminal mismatch')
    group=Path('/sys/fs/cgroup/system.slice')/(unit+'.service')
    if group.exists() and dict(line.split() for line in (group/'cgroup.events').read_text().splitlines()).get('populated')!='0':
        raise RuntimeError('worker still running')

def module(path,digest):
    data=read(path)
    if len(data)>65536 or hashlib.sha256(data).hexdigest()!=digest: raise RuntimeError('worker helper changed')
    result=types.ModuleType('fdec295_aggregate_runner');result.__file__=str(path)
    exec(compile(data,str(path),'exec'),result.__dict__)
    return result

def rows_from(root,mode,case,proof,corpus,expected):
    output=root/(mode+'.jsonl'); data=read(output); rows=[json.loads(line) for line in data.splitlines()]
    if (len(rows)!=expected+2 or rows[0].get('kind')!='start'
            or rows[-1]!={'kind':'complete','requests':expected,'snapshot_released':True}
            or case.get('output_sha256')!=SEEN[output] or proof.get('output_sha256')!=SEEN[output]):
        raise RuntimeError('worker output mismatch')
    start=rows[0]; mask=7 if mode in ('default','profile-7') else None
    if (start.get('mode')!=mode or start.get('mask')!=mask or start.get('context')!=2048 or start.get('threads')!=2
            or start.get('test_authority') is not True or start.get('stub') is not False):
        raise RuntimeError('worker parameters mismatch')
    for key in ('preparation_seconds','startup_seconds'):
        if not number(start.get(key)): raise RuntimeError('invalid setup timing')
    for value in (start.get('snapshot_bytes'),case.get('process_peak_rss_bytes'),case.get('cgroup_peak_bytes')):
        if type(value) is not int or value<=0: raise RuntimeError('invalid memory metric')
    if not number(case.get('elapsed_seconds'),True): raise RuntimeError('invalid elapsed time')
    events=case.get('memory_events')
    if not isinstance(events,dict) or any(type(events.get(k)) is not int or events[k]!=0 for k in ('oom','oom_kill','max')):
        raise RuntimeError('memory limit event')
    valid={}; errors=set(); calls=Counter(); times=[]; valid_times=[]
    for i,row in enumerate(rows[1:-1]):
        seconds=row.get('seconds'); decode=row.get('native_decode_calls')
        if (row.get('kind')!='request' or row.get('index')!=i or row.get('group')!=corpus[i]['group']
                or not number(seconds) or seconds>3600 or type(decode) is not int or decode not in (0,1,2)):
            raise RuntimeError('invalid request record')
        calls[decode]+=1; times.append(seconds)
        if row.get('outcome')=='schema_valid':
            valid[i]=validate(row.get('result'));valid_times.append(seconds)
        elif row.get('outcome')=='error' and type(row.get('error')) is str and 'result' not in row:
            errors.add(i)
        else: raise RuntimeError('invalid request outcome')
    if mode=='default' and (errors!={0} or calls[0]!=1 or rows[1].get('error')!='ClassificationFailed'):
        raise RuntimeError('default control failed')
    decisions={}
    for group in GROUPS:
        indexes=[i for i in valid if corpus[i]['group']==group]
        decisions[group]={h:{d:sum(valid[i]['security'][h]==d for i in indexes) for d in DECISIONS} for h in HEADS}
        decisions[group]['errors']=sum(i in errors and corpus[i]['group']==group for i in range(expected))
    summary={'schema_valid':len(valid),'errors':len(errors),'unrun':expected-len(valid)-len(errors),
             'status_counts':dict(Counter(v['status'] for v in valid.values())),
             'native_decode_calls_per_request':{str(i):calls[i] for i in (0,1,2)},
             'decisions_by_intended_group':decisions,
             'median_all_attempts_seconds':round(statistics.median(times),3) if times else None,
             'median_schema_valid_seconds':round(statistics.median(valid_times),3) if valid_times else None,
             'preparation_seconds':start['preparation_seconds'],'startup_seconds':start['startup_seconds'],
             'snapshot_bytes':start['snapshot_bytes'],'elapsed_seconds':case['elapsed_seconds'],
             'child_peak_rss_bytes':case['process_peak_rss_bytes'],'unit_cgroup_peak_bytes':case['cgroup_peak_bytes'],
             'memory_events':events}
    return summary,valid

def main():
    os.umask(0o077)
    if os.geteuid()!=0 or sys.version_info[:2]!=(3,13) or sys.argv[1:]: raise RuntimeError('invalid aggregate')
    private(ROOT,True);private(OLD,True)
    runner=module(ROOT/'run_worker_case.py',RUNNER_SHA); builder=runner.load_builder(); prepare=builder.load_prepare()
    common=prepare.load_selected_gate().load_gate().converter_module().load_previous().load_old().load_common()
    common.isolation('fdec295-aggregate'); before=builder.verify_preparation(prepare)
    build_path=ROOT/'worker-build-attestation.json'; build_terminal_path=ROOT/'worker-build-terminal.json'
    build=load(build_path); build_terminal=load(build_terminal_path)
    terminal(build_terminal,'fdec295-build-worker')
    if (build_terminal.get('schema')!='fdec295-worker-build-terminal/v1'
            or build_terminal.get('builder_sha256')!=runner.BUILDER_SHA
            or build_terminal.get('controller_sha256')!=runner.BUILD_CONTROLLER_SHA
            or build_terminal.get('report_sha256')!=SEEN[build_path]
            or build_terminal.get('preparation_terminal_sha256')!=before['preparation_terminal_sha256']
            or build.get('schema')!='fdec295-worker-build/v1' or build.get('phase')!='complete'
            or build.get('source_revision')!='042853b' or build.get('test_only') is not True or build.get('inputs')!=before
            or set(build.get('builds',{}))!={'default','private'}): raise RuntimeError('Q5 build mismatch')
    for mode,count in (('default',0),('private',3)):
        item=build['builds'][mode]; binary=Path(item['binary']); log=ROOT/(mode+'-build.log')
        private(binary);private(log)
        if (binary.parent!=ROOT/('target-'+mode)/'release/deps' or not binary.name.startswith('fdemailclassifier_core-')
                or item.get('qualified_identity_count')!=count or bind(binary)!=item.get('sha256') or bind(log)!=item.get('log_sha256')):
            raise RuntimeError('Q5 build artifact mismatch')
    corpus_doc=load(ROOT/'corpus.json'); corpus=corpus_doc['rows']
    if (corpus_doc.get('schema')!='fdec-artificial-safety-smoke/v1' or corpus_doc.get('source')!='newly_invented'
            or len(corpus)!=24 or [r['index'] for r in corpus]!=list(range(24))
            or any(sum(r['group']==g for r in corpus)!=8 for g in GROUPS)
            or SEEN[ROOT/'corpus.json']!=before['verified']['corpus_sha256']):
        raise RuntimeError('invented corpus mismatch')
    controller=ROOT/'launch_worker_case.py'
    if bind(controller)!=CONTROLLER_SHA: raise RuntimeError('Q5 controller changed')
    results={}; q5_valid={}
    for mode,mask in (('default',0),('profile-7',7)):
        case_path=ROOT/(mode+'-case.json'); proof_path=ROOT/(mode+'-terminal.json')
        case=load(case_path);proof=load(proof_path);terminal(proof,'fdec295-case-'+mode)
        if (proof.get('schema')!='fdec295-worker-terminal/v1' or proof.get('runner_sha256')!=RUNNER_SHA
                or proof.get('controller_sha256')!=CONTROLLER_SHA or proof.get('case_sha256')!=SEEN[case_path]
                or proof.get('build_sha256')!=SEEN[build_path] or proof.get('build_terminal_sha256')!=SEEN[build_terminal_path]
                or case.get('schema')!='fdec295-worker-case/v1' or case.get('phase')!='complete'
                or case.get('mode')!=mode or case.get('mask')!=mask or case.get('test_only') is not True
                or case.get('real_mail') is not False or case.get('inputs')!=before
                or case.get('build_sha256')!=SEEN[build_path] or case.get('build_terminal_sha256')!=SEEN[build_terminal_path]
                or case.get('binary_sha256')!=build['builds']['default' if mask==0 else 'private']['sha256']
                or os.path.lexists(ROOT/(mode+'-start-uncertain.json'))): raise RuntimeError('Q5 case mismatch')
        for suffix,key in (('-stdout.log','stdout_sha256'),('-stderr.log','stderr_sha256')):
            log=ROOT/(mode+suffix);private(log)
            if bind(log)!=case.get(key): raise RuntimeError('Q5 case log mismatch')
        results[mode],valid=rows_from(ROOT,mode,case,proof,corpus,1 if mask==0 else 24)
        if mask==7:q5_valid=valid
    prev=prepare.load_selected_gate().load_gate().converter_module().load_previous(); previous=prev.verify()
    baseline_build_path=OLD/'build-attestation.json'; baseline_case_path=OLD/'profile-7-case.json'; baseline_proof_path=OLD/'profile-7-terminal.json'
    baseline_build=load(baseline_build_path); baseline_case=load(baseline_case_path);baseline_proof=load(baseline_proof_path)
    terminal(baseline_proof,'fdec294-case-profile-7')
    old_runner=OLD/'run_case.py';private(old_runner)
    if (bind(old_runner)!=OLD_RUNNER_SHA or baseline_proof.get('schema')!='fdec294-terminal/v1'
            or baseline_proof.get('runner_sha256')!=OLD_RUNNER_SHA or baseline_proof.get('case_sha256')!=SEEN[baseline_case_path]
            or baseline_proof.get('build_attestation_sha256')!=SEEN[baseline_build_path]
            or baseline_build.get('schema')!='fdec294-build/v1' or baseline_build.get('phase')!='complete'
            or baseline_build.get('source_revision')!='94d0506' or baseline_build.get('test_only') is not True
            or baseline_build.get('inputs')!=previous
            or baseline_case.get('schema')!='fdec294-case/v1' or baseline_case.get('phase')!='complete'
            or baseline_case.get('mode')!='profile-7' or baseline_case.get('mask')!=7 or baseline_case.get('test_only') is not True
            or baseline_case.get('real_mail') is not False or baseline_case.get('inputs')!=previous
            or baseline_case.get('build_attestation_sha256')!=SEEN[baseline_build_path]
            or baseline_case.get('binary_sha256')!=baseline_build['builds']['private']['sha256']
            or previous.get('corpus_sha256')!=SEEN[ROOT/'corpus.json']
            or set(baseline_build.get('builds',{}))!={'default','private'}
            or os.path.lexists(OLD/'profile-7-start-uncertain.json')): raise RuntimeError('Q8 baseline mismatch')
    for mode,count in (('default',0),('private',3)):
        item=baseline_build['builds'][mode]; binary=Path(item['binary']); log=OLD/(mode+'-build.log')
        if (binary.parent!=OLD/('target-'+mode)/'release/deps' or not binary.name.startswith('fdemailclassifier_core-')
                or item.get('qualified_identity_count')!=count or bind(binary)!=item.get('sha256')
                or bind(log)!=item.get('log_sha256')): raise RuntimeError('Q8 build artifact mismatch')
    for suffix,key in (('-stdout.log','stdout_sha256'),('-stderr.log','stderr_sha256')):
        log=OLD/('profile-7'+suffix);private(log)
        if bind(log)!=baseline_case.get(key): raise RuntimeError('Q8 log mismatch')
    q8_summary,q8_valid=rows_from(OLD,'profile-7',baseline_case,baseline_proof,corpus,24)
    indexes=sorted(set(q8_valid)&set(q5_valid)); pairs=[(q8_valid[i],q5_valid[i]) for i in indexes]
    comparison={'paired_schema_valid':len(pairs),'whole_result_equal':sum(a==b for a,b in pairs),
                'topic_set_equal':sum(set(a['topics'])==set(b['topics']) for a,b in pairs)}
    for field in ('status','priority','suggested_action'):
        comparison[field+'_equal']=sum(a[field]==b[field] for a,b in pairs)
    comparison['security_transitions']={}
    for head in HEADS:
        counts=Counter((a['security'][head],b['security'][head]) for a,b in pairs)
        comparison['security_transitions'][head]={a+' -> '+b:counts[a,b] for a in DECISIONS for b in DECISIONS}
    inspection=load(ROOT/'selected-v1-inspection.json')
    if builder.verify_preparation(prepare)!=before or prev.verify()!=previous:
        raise RuntimeError('aggregate inputs changed')
    for path,digest in list(SEEN.items()):
        if sha(path)!=digest: raise RuntimeError('aggregate record changed')
    terminal(baseline_proof,'fdec294-case-profile-7')
    for mode in ('default','profile-7'): terminal(load(ROOT/(mode+'-terminal.json')),'fdec295-case-'+mode)
    summary={'schema':'fdec295-aggregate/v1','scope':'24 newly invented cases; labels are author intentions, not independent truth',
             'limitations':'No real-mail accuracy or safety claim. Route fallback is not visible. Native decode counts are calls, not successful completions. Child RSS may include verification subprocesses; unit memory includes verification and filesystem cache. One observation per candidate.',
             'selected_q5_tensor_types':inspection['tensor_types'],'q5_default_control':results['default'],
             'q5_full':results['profile-7'],'q8_full':q8_summary,'q5_against_q8':comparison}
    fd=os.open(ROOT/'aggregate-v1.json',os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w',encoding='ascii') as file:
        json.dump(summary,file,sort_keys=True,separators=(',',':'));file.flush();os.fsync(file.fileno())
    print('Private grouped Q5/Q8 aggregate written.')

if __name__=='__main__':main()
