#!/usr/bin/env python3
"""Independently recount completed FDEC-298 cases without loading any model.

Run only after every case and the initial aggregate have finished. The report
is root-private because the long case is a single invented example. The only
standard output is PASS or FAIL; private values and hashes are never printed.
"""
import errno
import hashlib
import json
import math
import os
import re
import resource
import socket
import stat
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path('/root/fdec298-context-20261206-v3')
OLD = Path('/root/fdec297-microbatch-shared-20261206-v2')
MANIFEST_SHA = '7b1d3b38463a5b663aef63bafd0e8aa4fc5c44a5420f9c34fbed2a78e3e31fbe'
MODES = ('prepare','build','default','baseline','small')
HEADS = ('spam','phishing','malware')
STATES = ('clear','flagged','unknown')
GROUPS = ('ordinary','spam','phishing')
TOPICS = frozenset(('work','personal','finance','shopping','travel','social',
                    'newsletters','marketing','education','health','legal','other'))
SEEN = {}


def fail():
    raise ValueError('independent recount failed')


def isolation():
    unit = 'fdec298v3-independent-recount'
    line = Path('/proc/self/cgroup').read_text('ascii').strip()
    if line != '0::/system.slice/' + unit + '.service':
        fail()
    group = Path('/sys/fs/cgroup') / line[4:]
    if int((group/'memory.max').read_text()) != 9663676416 or int((group/'memory.swap.max').read_text()) != 0:
        fail()
    quota, period = map(int,(group/'cpu.max').read_text().split())
    if quota <= 0 or period <= 0 or quota > 2 * period or not 0 < int((group/'pids.max').read_text()) <= 128:
        fail()
    if os.stat('/proc/self/ns/net').st_ino == os.stat('/proc/1/ns/net').st_ino:
        fail()
    for family in (socket.AF_INET,socket.AF_INET6,socket.AF_UNIX,socket.AF_NETLINK,socket.AF_PACKET):
        for kind in (socket.SOCK_STREAM,socket.SOCK_DGRAM):
            try:
                candidate = socket.socket(family,kind)
            except OSError as exc:
                if exc.errno in (errno.EPERM,errno.EACCES,errno.EAFNOSUPPORT):
                    continue
                raise
            candidate.close()
            fail()
    for descriptor in Path('/proc/self/fd').iterdir():
        try:
            if stat.S_ISSOCK(descriptor.stat().st_mode):
                fail()
        except FileNotFoundError:
            pass
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    return group


def private(path,directory=False):
    info = path.lstat()
    if (not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode))
            or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077
            or path.resolve(strict=True) != path or (not directory and info.st_nlink != 1)):
        fail()
    return info


def read(path):
    info = private(path)
    fd = os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as file:
        actual = os.fstat(file.fileno())
        if (info.st_dev,info.st_ino) != (actual.st_dev,actual.st_ino):
            fail()
        data = file.read()
    digest = hashlib.sha256(data).hexdigest()
    if path in SEEN and SEEN[path] != digest:
        fail()
    SEEN[path] = digest
    return data


def pairs(values):
    result = {}
    for key,value in values:
        if key in result:
            fail()
        result[key] = value
    return result


def parse(data):
    return json.loads(data,object_pairs_hook=pairs,parse_constant=lambda _:fail())


def load(path):
    return parse(read(path))


def digest(path):
    return hashlib.sha256(read(path)).hexdigest()


def normal_library(path):
    target = ROOT/'target-normal'
    for directory in (target,target/'release',target/'release/deps'):
        private(directory,True)
    alias = target/'release/libfdemailclassifier_core.rlib'
    if (path.parent != target/'release/deps' or not path.name.startswith('libfdemailclassifier_core-')
            or path.suffix != '.rlib' or list((target/'release/deps').glob('libfdemailclassifier_core-*.rlib')) != [path]):
        fail()
    info,other = path.lstat(),alias.lstat()
    if (not stat.S_ISREG(info.st_mode) or not stat.S_ISREG(other.st_mode)
            or info.st_uid != 0 or other.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077
            or info.st_nlink != 2 or other.st_nlink != 2
            or (info.st_dev,info.st_ino) != (other.st_dev,other.st_ino)
            or path.resolve(strict=True) != path or alias.resolve(strict=True) != alias):
        fail()
    fd = os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as file:
        opened = os.fstat(file.fileno())
        if (opened.st_dev,opened.st_ino,opened.st_nlink) != (info.st_dev,info.st_ino,2):
            fail()
        data = file.read()
        after = os.fstat(file.fileno())
        if (after.st_dev,after.st_ino,after.st_nlink,after.st_size) != (info.st_dev,info.st_ino,2,info.st_size):
            fail()
    final = alias.lstat()
    if (final.st_dev,final.st_ino,final.st_nlink) != (info.st_dev,info.st_ino,2):
        fail()
    if any(marker in data for marker in (b'FDEC298 general role=',b'FDEC298 security status=',b'FDEC298 guard role=')):
        fail()
    return hashlib.sha256(data).hexdigest()


def quiet():
    for root,prefix in ((ROOT,'fdec298v3-'),(OLD,'fdec297v2-')):
        for mode in MODES:
            if os.path.lexists(root/(mode+'-start-uncertain.json')):
                fail()
            group = Path('/sys/fs/cgroup/system.slice')/(prefix+mode+'.service')
            if group.exists() and dict(line.split() for line in (group/'cgroup.events').read_text().splitlines()).get('populated') != '0':
                fail()


def terminal(proof,unit):
    state = proof.get('state',{})
    keys = ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus')
    if (proof.get('phase') != 'complete' or proof.get('unit') != unit
            or tuple(state.get(k) for k in keys) != ('loaded','active','exited','success','1','0')
            or state.get('ControlGroup') not in ('','/system.slice/'+unit+'.service')):
        fail()


def classification(value):
    if type(value) is not dict or set(value) != {'schema_version','status','topics','priority','security','suggested_action'}:
        fail()
    topics, security = value['topics'],value['security']
    if (value['schema_version'] != '1' or value['status'] not in ('classified','unknown','abstained')
            or type(topics) is not list or len(topics) > 12
            or any(type(t) is not str or t not in TOPICS for t in topics) or len(set(topics)) != len(topics)
            or value['priority'] not in ('unknown','low','normal','high','urgent')
            or value['suggested_action'] not in ('none','review','reply','archive')
            or type(security) is not dict or set(security) != set(HEADS)
            or any(security[h] not in STATES for h in HEADS)):
        fail()
    if value['status'] == 'classified' and not topics:
        fail()
    if value['status'] != 'classified' and (topics or value['priority'] != 'unknown' or value['suggested_action'] != 'review'):
        fail()
    return value


def finite(value,positive=False):
    return type(value) in (float,int) and math.isfinite(value) and (0 < value <= 3600 if positive else 0 <= value <= 3600)


def traces(raw,count,context):
    """Independent request/role parser; no raw lines escape this function."""
    result = [{'general':{},'security':None,'guard':[],'native':[]} for _ in range(count)]
    current, next_marker = None, 0
    marker = re.compile(r'FDEC297 request index=(\d+)')
    route = re.compile(r'FDEC298 general role=(\d+) origin=(\w+) status=(\w+) attempts=(\d+)$')
    security = re.compile(r'FDEC298 security status=(ok|error)$')
    guard = re.compile(r'FDEC298 guard role=(\d+) general=(\d+) call=(\d+) tokens=(-?\d+) capacity=(\d+)$')
    native = re.compile(r'FDEC297 (tokenize|generation|security|generation_decode|security_decode) (.*)$')
    shape = {'tokenize':{'role','tokens','capacity'},
             'generation':{'role','status','tokens','context','max','ubatch','causal'},
             'security':{'role','tokens','context','ubatch','causal'},
             'generation_decode':{'role','status'},'security_decode':{'role','status'}}
    for line in raw.decode('utf-8','strict').splitlines():
        match = marker.search(line)
        if match:
            index = int(match.group(1))
            if index != next_marker or index >= count:
                fail()
            current, next_marker = index,index+1
            continue
        match_route,match_security,match_guard,match_native = route.search(line),security.search(line),guard.search(line),native.search(line)
        if not any((match_route,match_security,match_guard,match_native)):
            if 'FDEC298 ' in line:
                fail()
            continue
        if current is None:
            fail()
        target = result[current]
        if match_route:
            role,origin,status,attempts = match_route.groups(); role,attempts = int(role),int(attempts)
            if (role not in (0,1) or role in target['general'] or origin not in ('UncalibratedModel','SafeFallback','Error')
                    or (origin == 'Error' and (status not in ('InputTooLong','Verification','Other') or attempts != 0))
                    or (origin != 'Error' and (status not in ('Classified','Unknown','Abstained') or not 1 <= attempts <= 3))):
                fail()
            target['general'][role] = {'origin':origin,'status':status,'attempts':attempts}
        elif match_security:
            if target['security'] is not None:
                fail()
            target['security'] = match_security.group(1)
        elif match_guard:
            role,kind,call,tokens,capacity = map(int,match_guard.groups())
            if (role not in (0,1,2) or kind != (0 if role == 2 else 1)
                    or call not in ((0,) if role == 2 else (0,1)) or capacity != context
                    or any(item['role'] == role and item['call'] == call for item in target['guard'])
                    or tokens == -2147483648 or tokens < 0 and -tokens <= capacity or tokens > capacity
                    or call == 1 and not any(g['role'] == role and g['call'] == 0 and g['tokens'] > 0 for g in target['guard'])):
                fail()
            target['guard'].append({'role':role,'general':kind,'call':call,'tokens':tokens,'capacity':capacity})
        else:
            kind = match_native.group(1); values = {}
            for item in match_native.group(2).split():
                key,sep,value = item.partition('=')
                if not sep or key in values or re.fullmatch(r'-?\d+',value) is None:
                    fail()
                values[key] = int(value)
            if (set(values) != shape[kind] or values['role'] not in (0,1,2)
                    or kind.startswith('generation') and values['role'] not in (0,1)
                    or kind.startswith('security') and values['role'] != 2):
                fail()
            target['native'].append((kind,values))
    if next_marker != count:
        fail()
    for item in result:
        starts,ends = set(),set()
        for label,values in item['native']:
            if label in ('generation','security'):
                key = (label,values['role'])
                if key in starts:
                    fail()
                starts.add(key)
            if label.endswith('_decode'):
                key = (label.removesuffix('_decode'),values['role'])
                if key not in starts or key in ends:
                    fail()
                ends.add(key)
    return result


def route_kind(value):
    general = value['general']
    if any(v['origin'] == 'Error' for v in general.values()):
        return 'provider_error'
    if set(general) != {0,1}:
        return 'incomplete'
    usable = {role:(v['origin'] == 'UncalibratedModel' and v['status'] == 'Classified'
                    and 1 <= v['attempts'] <= 3) for role,v in general.items()}
    if usable[0] and usable[1]: return 'both'
    if usable[0]: return 'first_only'
    if usable[1]: return 'second_only'
    return 'no_usable_provider'


def role_details(entries):
    roles = {}
    for role,kind in ((0,'generation'),(1,'generation'),(2,'security')):
        starts = [v for k,v in entries if k == kind and v['role'] == role]
        ends = [v for k,v in entries if k == kind+'_decode' and v['role'] == role]
        if len(starts) > 1 or len(ends) > 1: fail()
        start = starts[0] if starts else {}
        tokens = [v for k,v in entries if k == 'tokenize' and v['role'] == role]
        status = ends[0]['status'] if ends else None
        if not start: outcome = 'not_reached'
        elif kind == 'generation' and start['status'] != 0: outcome = 'tokenization_error'
        elif kind == 'security' and start['tokens'] < 0: outcome = 'tokenization_limit'
        elif kind == 'generation' and start['tokens']+start['max'] > start['context']: outcome = 'context_limit'
        elif status is None: outcome = 'decode_not_reached'
        else: outcome = 'decode_succeeded' if status == 0 else 'decode_failed'
        roles[str(role)] = {'outcome':outcome,'start':start,'tokenize':tokens,'decode_status':status,
                            'split_eligible':bool(status == 0 and start.get('tokens',0) > start.get('ubatch',0))}
    return roles


def build_and_proofs(code_sha):
    for mode in MODES:
        proof = load(ROOT/(mode+'-terminal.json'))
        artifact = ROOT/('preparation.json' if mode == 'prepare' else 'build-attestation.json' if mode == 'build' else mode+'-case.json')
        if (proof.get('schema') != 'fdec298-terminal/v1' or proof.get('mode') != mode
                or proof.get('code_sha256') != code_sha or proof.get('artifact_sha256') != digest(artifact)):
            fail()
        terminal(proof,'fdec298v3-'+mode)
    preparation,build = load(ROOT/'preparation.json'),load(ROOT/'build-attestation.json')
    if (preparation.get('schema') != 'fdec298-preparation/v1' or preparation.get('phase') != 'complete'
            or preparation.get('test_only') is not True or build.get('schema') != 'fdec298-build/v1'
            or build.get('phase') != 'complete' or build.get('test_only') is not True
            or build.get('inputs') != preparation.get('inputs') or set(build.get('builds',{})) != {'default','private'}):
        fail()
    for mode in ('default','private'):
        item = build['builds'][mode]; binary = Path(item['binary']); config = item['configuration']
        if (binary.parent != ROOT/('target-'+mode)/'release/deps' or not binary.name.startswith('fdemailclassifier_core-')
                or item.get('qualified_identity_count') != (0 if mode == 'default' else 3)
                or digest(binary) != item['sha256'] or digest(ROOT/(mode+'-build.log')) != item['log_sha256']):
            fail()
        cache,flags = Path(config['cache']),Path(config['flags'])
        if (not cache.is_relative_to(ROOT/('target-'+mode)/'release/build')
                or not flags.is_relative_to(ROOT/('target-'+mode)/'release/build')
                or digest(cache) != config['cache_sha256'] or digest(flags) != config['flags_sha256']):
            fail()
        text,compiler = read(cache).decode('utf-8'),read(flags).decode('utf-8')
        for name in ('FDEC_AVX2','FDEC_SHARED_LORA','FDEC_SHARED_TEST_COUNTERS','FDEC_SMALL_CPU_UBATCH'):
            if text.count(name+':BOOL=ON\n') != 1: fail()
        if (text.count('FDEC_VULKAN:UNINITIALIZED=OFF\n') != 1
                or any(text.count(name+':BOOL=OFF\n') != 1 for name in ('GGML_CUDA','GGML_METAL','GGML_VULKAN'))
                or '-DFDEC_SMALL_CPU_UBATCH=1' not in compiler):
            fail()
    for name,key in (('technical-test.log','technical_log_sha256'),('route-test.log','route_log_sha256'),('normal-build.log','normal_log_sha256')):
        if digest(ROOT/name) != build[key]: fail()
    if normal_library(Path(build['normal_library'])) != build['normal_library_sha256']: fail()
    return preparation['inputs'],build


def case(mode,before,build,corpus):
    item = load(ROOT/(mode+'-case.json'))
    output = read(ROOT/('case-'+mode)/('default.jsonl' if mode == 'default' else 'profile-7.jsonl'))
    log = read(ROOT/(mode+'-case.log'))
    if (item.get('schema') != 'fdec298-case/v1' or item.get('phase') != 'complete' or item.get('mode') != mode
            or item.get('inputs') != before or item.get('build_sha256') != SEEN[ROOT/'build-attestation.json']
            or item.get('binary_sha256') != build['builds']['default' if mode == 'default' else 'private']['sha256']
            or item.get('output_sha256') != hashlib.sha256(output).hexdigest()
            or item.get('log_sha256') != hashlib.sha256(log).hexdigest()): fail()
    rows = [parse(line) for line in output.splitlines()]
    count = 1 if mode == 'default' else 25
    if (len(rows) != count+2 or rows[0].get('kind') != 'start'
            or rows[-1] != {'kind':'complete','requests':count,'snapshot_released':True}): fail()
    start = rows[0]; context = 1280 if mode == 'small' else 2048
    if (start.get('mode') != ('default' if mode == 'default' else 'profile-7') or start.get('mask') != 7
            or start.get('context') != context or start.get('threads') != 2 or start.get('test_authority') is not True
            or start.get('stub') is not False or not finite(start.get('preparation_seconds')) or not finite(start.get('startup_seconds'))
            or type(start.get('snapshot_bytes')) is not int or start['snapshot_bytes'] <= 0): fail()
    for key in ('process_peak_rss_bytes','cgroup_peak_bytes'):
        if type(item.get(key)) is not int or item[key] <= 0: fail()
    if not finite(item.get('elapsed_seconds'),True): fail()
    memory = item.get('memory_events',{})
    if any(type(memory.get(k)) is not int or memory[k] != 0 for k in ('oom','oom_kill','max')): fail()
    diagnostics = traces(log,count,context); valid,errors,calls,times = {},0,Counter(),[]
    for index,row in enumerate(rows[1:-1]):
        decode,seconds = row.get('native_decode_calls'),row.get('seconds')
        if (row.get('kind') != 'request' or row.get('index') != index or row.get('group') != corpus[index]['group']
                or type(decode) is not int or decode not in (0,1,2) or not finite(seconds)
                or sum(label == 'generation_decode' for label,_ in diagnostics[index]['native']) != decode): fail()
        calls[decode] += 1; times.append(seconds)
        if row.get('outcome') == 'schema_valid':
            valid[index] = classification(row.get('result'))
            if mode != 'default':
                trace = diagnostics[index]
                if (set(trace['general']) != {0,1} or trace['security'] != 'ok'
                        or {(g['role'],g['call']) for g in trace['guard'] if g['tokens'] > 0} != {(0,0),(0,1),(1,0),(1,1),(2,0)}): fail()
        elif row.get('outcome') == 'error' and type(row.get('error')) is str and 'result' not in row:
            errors += 1
        else: fail()
    if mode == 'default' and (errors != 1 or rows[1].get('error') != 'ClassificationFailed' or calls[0] != 1): fail()
    short_count = min(count,24); sv = sum(i < 24 for i in valid)
    se = sum(r['outcome'] == 'error' for r in rows[1:short_count+1])
    decisions = {g:{h:{s:sum(v['security'][h] == s for i,v in valid.items() if i < 24 and corpus[i]['group'] == g)
                        for s in STATES} for h in HEADS} for g in GROUPS}
    summary = {'valid':len(valid),'errors':errors,'unrun':count-len(valid)-errors,'short_valid':sv,
        'short_errors':se,'short_unrun':short_count-sv-se,'short_status_counts':dict(Counter(valid[i]['status'] for i in valid if i < 24)),
        'short_security_by_intended_group':decisions,
        'short_route_counts':dict(Counter(route_kind(diagnostics[i]) for i in range(short_count))),
        'short_security_route_counts':dict(Counter(diagnostics[i]['security'] or 'not_reached' for i in range(short_count))),
        'short_guard_overflows':sum(any(g['role'] in (0,1) and g['general'] == 1 and g['call'] == 0 and g['tokens'] < 0
                                        for g in diagnostics[i]['guard']) for i in range(short_count)),
        'long_outcome':rows[25].get('outcome') if count == 25 else None,
        'long_status_private':valid[24]['status'] if 24 in valid else None,
        'decode_calls':{str(n):calls[n] for n in (0,1,2)},'median_short_seconds':round(statistics.median(times[:24]),3),
        'long_seconds':round(times[24],3) if count == 25 else None,'preparation_seconds':start['preparation_seconds'],
        'startup_seconds':start['startup_seconds'],'snapshot_bytes':start['snapshot_bytes'],
        'process_peak_rss_bytes':item['process_peak_rss_bytes'],'cgroup_peak_bytes':item['cgroup_peak_bytes'],'memory_events':memory}
    return summary,valid,diagnostics


def main():
    os.umask(0o077)
    if os.geteuid() != 0 or sys.argv[1:]: fail()
    group = isolation()
    for directory in (Path('/root'),ROOT,OLD): private(directory,True)
    quiet()
    manifest_raw = read(ROOT/'code-sha256.json')
    if hashlib.sha256(manifest_raw).hexdigest() != MANIFEST_SHA: fail()
    code = parse(manifest_raw)
    if set(code) != {'controller.py','private_prepare.py','private_run.py','overlay.py','boundary_probe.rs','route_probe.rs'}: fail()
    for name,expected in code.items():
        if digest(ROOT/name) != expected: fail()
    before,build = build_and_proofs(MANIFEST_SHA)
    corpus_doc = load(ROOT/'corpus.json'); corpus = corpus_doc['rows']
    if (corpus_doc.get('schema') != 'fdec-artificial-safety-smoke/v1' or corpus_doc.get('source') != 'newly_invented'
            or len(corpus) != 25 or [r.get('index') for r in corpus] != list(range(25))
            or any(sum(r.get('group') == g for r in corpus[:24]) != 8 for g in GROUPS)
            or corpus[24].get('group') != 'ordinary' or SEEN[ROOT/'corpus.json'] != before['corpus_sha256']
            or digest(OLD/'corpus.json') != SEEN[ROOT/'corpus.json']): fail()
    runs = {mode:case(mode,before,build,corpus) for mode in ('default','baseline','small')}
    old_proof = load(OLD/'small-terminal.json'); old_case = load(OLD/'small-case.json')
    old_build = load(OLD/'build-attestation.json'); old_output = read(OLD/'case-small/profile-7.jsonl')
    terminal(old_proof,'fdec297v2-small')
    if (old_proof.get('schema') != 'fdec297-terminal/v1' or old_proof.get('mode') != 'small'
            or old_proof.get('code_sha256') != before['previous']['prior_code_sha256']
            or old_proof.get('artifact_sha256') != SEEN[OLD/'small-case.json']
            or old_case.get('schema') != 'fdec297-case/v1' or old_case.get('phase') != 'complete'
            or old_case.get('mode') != 'small' or old_case.get('inputs') != before['previous']['prior']
            or old_build.get('schema') != 'fdec297-build/v1' or old_build.get('phase') != 'complete'
            or old_build.get('inputs') != before['previous']['prior']
            or old_case.get('output_sha256') != SEEN[OLD/'case-small/profile-7.jsonl']
            or old_case.get('build_sha256') != SEEN[OLD/'build-attestation.json']
            or old_case.get('binary_sha256') != old_build['builds']['small']['sha256']
            or SEEN[OLD/'small-case.json'] != before['previous']['prior_case_sha256']
            or SEEN[OLD/'case-small/profile-7.jsonl'] != before['previous']['prior_output_sha256']
            or SEEN[OLD/'build-attestation.json'] != before['previous']['prior_build_sha256']): fail()
    prior_rows = [parse(line) for line in old_output.splitlines()]
    if (len(prior_rows) != 27 or prior_rows[0].get('context') != 2048
            or prior_rows[-1] != {'kind':'complete','requests':25,'snapshot_released':True}): fail()
    prior_valid = {}
    for i,row in enumerate(prior_rows[1:-1]):
        if row.get('index') != i or row.get('group') != corpus[i]['group']: fail()
        if row.get('outcome') == 'schema_valid': prior_valid[i] = classification(row.get('result'))
        elif row.get('outcome') != 'error': fail()
    base,small = runs['baseline'],runs['small']; old_pairs = sorted(set(prior_valid)&set(base[1]))
    paired = sorted(set(base[1])&set(small[1])); short = [i for i in paired if i < 24]
    prior_compare = {'paired':len(old_pairs),'full_equal':sum(prior_valid[i] == base[1][i] for i in old_pairs),
                     'security_equal':{h:sum(prior_valid[i]['security'][h] == base[1][i]['security'][h] for i in old_pairs) for h in HEADS}}
    transitions = {h:{left+' -> '+right:sum(base[1][i]['security'][h] == left and small[1][i]['security'][h] == right for i in short)
                      for left in STATES for right in STATES} for h in HEADS}
    comparison = {'paired':len(paired),'full_equal':sum(base[1][i] == small[1][i] for i in paired),
                  'topics_equal':sum(set(base[1][i]['topics']) == set(small[1][i]['topics']) for i in paired),
                  'status_equal':sum(base[1][i]['status'] == small[1][i]['status'] for i in paired),
                  'priority_equal':sum(base[1][i]['priority'] == small[1][i]['priority'] for i in paired),
                  'suggested_action_equal':sum(base[1][i]['suggested_action'] == small[1][i]['suggested_action'] for i in paired),
                  'security_equal':{h:sum(base[1][i]['security'][h] == small[1][i]['security'][h] for i in paired) for h in HEADS},
                  'short_paired':len(short),'short_security_transitions':transitions,'long_paired':24 in paired,
                  'long_full_equal':(base[1][24] == small[1][24]) if 24 in paired else None}
    native_long = {mode:role_details(runs[mode][2][24]['native']) for mode in ('baseline','small')}
    route_long = {mode:{'general':{str(k):v for k,v in runs[mode][2][24]['general'].items()},
                        'security':runs[mode][2][24]['security'],'guard':runs[mode][2][24]['guard']}
                  for mode in ('baseline','small')}
    primary = load(ROOT/'aggregate.json')
    if (primary.get('schema') != 'fdec298-aggregate/v1' or primary.get('phase') != 'complete'
            or primary.get('test_only') is not True or primary.get('real_mail') is not False
            or primary.get('default_control') != runs['default'][0] or primary.get('baseline') != base[0]
            or primary.get('small') != small[0] or primary.get('comparison') != comparison
            or primary.get('prior_vs_fresh_baseline') != prior_compare or primary.get('native_long') != native_long
            or primary.get('route_long_private') != route_long): fail()
    for path,expected in list(SEEN.items()):
        if digest(path) != expected: fail()
    if normal_library(Path(build['normal_library'])) != build['normal_library_sha256']: fail()
    quiet()
    events = dict(line.split() for line in (group/'memory.events').read_text().splitlines())
    if any(events.get(k) != '0' for k in ('oom','oom_kill','max')): fail()
    report = {'schema':'fdec298-independent-recount/v1','phase':'complete','test_only':True,'real_mail':False,
              'default_control':runs['default'][0],'baseline':base[0],'small':small[0],
              'prior_vs_fresh_baseline':prior_compare,'comparison':comparison,'native_long':native_long,
              'route_long_private':route_long,
              'limitations':['invented inputs; no quality or authorization claim',
                             'unit peaks include verification and filesystem cache',
                             'model weights are not reread; selected lineage relies on retained preparation proofs']}
    fd = os.open(ROOT/'independent-recount-v1.json',os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w',encoding='ascii') as file:
        json.dump(report,file,sort_keys=True,separators=(',',':'));file.flush();os.fsync(file.fileno())


if __name__ == '__main__':
    try:
        main()
    except Exception:
        print('FAIL')
        sys.exit(1)
    print('PASS')
