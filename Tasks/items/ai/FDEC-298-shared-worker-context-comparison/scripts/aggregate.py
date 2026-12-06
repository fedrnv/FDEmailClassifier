#!/usr/bin/env python3
"""Recount protected results and retain only anonymous aggregate observations."""
import hashlib
import json
import math
import os
import re
import stat
import statistics
import subprocess
import sys
import types
from collections import Counter
from pathlib import Path

ROOT = Path('/root/fdec298-context-20261206-v3')
OLD = Path('/root/fdec297-microbatch-shared-20261206-v2')
PACKAGE = Path('/root/fdec279-private-v3-20261205/pkg-private')
HEADS = ('spam','phishing','malware')
STATES = ('clear','flagged','unknown')
MODES = ('prepare','build','default','baseline','small')
FIELDS = ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus')
CODE_MANIFEST_SHA = '7b1d3b38463a5b663aef63bafd0e8aa4fc5c44a5420f9c34fbed2a78e3e31fbe'
OBSERVED = {}


def checked_read(path, directory=False):
    info = path.lstat()
    public_verifiers = {PACKAGE.parent/'verify_builds.py', PACKAGE.parent/'source-identities.json'}
    if not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)):
        raise RuntimeError('invalid bootstrap object')
    forbidden = 0o022 if path in public_verifiers else 0o077
    if info.st_uid != 0 or stat.S_IMODE(info.st_mode) & forbidden or path.resolve(strict=True) != path:
        raise RuntimeError('invalid bootstrap object permissions')
    if directory:
        return None
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        opened = os.fstat(file.fileno())
        if opened.st_nlink != 1 or (opened.st_dev,opened.st_ino) != (info.st_dev,info.st_ino):
            raise RuntimeError('bootstrap object changed')
        return file.read()


def load_module(path, digest, name):
    data = tracked(path)
    if hashlib.sha256(data).hexdigest() != digest:
        raise RuntimeError('checked helper changed')
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), module.__dict__)
    return module


def finite(value):
    return type(value) in (float,int) and math.isfinite(value) and 0 <= value <= 3600


def tracked(path):
    data = checked_read(path)
    digest = hashlib.sha256(data).hexdigest()
    if path in OBSERVED and OBSERVED[path] != digest:
        raise RuntimeError('observed artifact changed')
    OBSERVED[path] = digest
    return data


def quiet_stages():
    for mode in MODES:
        if os.path.lexists(ROOT/(mode+'-start-uncertain.json')):
            raise RuntimeError('stage requires reconciliation')
        group = Path('/sys/fs/cgroup/system.slice')/('fdec298v3-'+mode+'.service')
        if group.exists() and dict(line.split() for line in (group/'cgroup.events').read_text().splitlines()).get('populated') != '0':
            raise RuntimeError('case cgroup still populated')


def native_observations(text, count):
    """Associate native role diagnostics with the request marker, without input text."""
    found = {index:[] for index in range(count)}
    markers = []
    current = None
    pattern = re.compile(r'FDEC297 (tokenize|generation|security|generation_decode|security_decode) (.*)$')
    for line in text.splitlines():
        mark = re.search(r'FDEC297 request index=(\d+)', line)
        if mark:
            current = int(mark.group(1))
            if current not in found:
                raise RuntimeError('unexpected request diagnostic')
            markers.append(current)
            continue
        match = pattern.search(line)
        if not match:
            continue
        if current is None:
            raise RuntimeError('native diagnostic before request')
        values = {}
        for field in match.group(2).split():
            key, sep, value = field.partition('=')
            if not sep or key in values or not re.fullmatch(r'-?\d+', value):
                raise RuntimeError('malformed native diagnostic')
            values[key] = int(value)
        expected = {'tokenize':{'role','tokens','capacity'},
                    'generation':{'role','status','tokens','context','max','ubatch','causal'},
                    'security':{'role','tokens','context','ubatch','causal'},
                    'generation_decode':{'role','status'},'security_decode':{'role','status'}}
        label = match.group(1)
        if (set(values) != expected[label] or values['role'] not in (0,1,2)
                or label.startswith('generation') and values['role'] not in (0,1)
                or label.startswith('security') and values['role'] != 2):
            raise RuntimeError('invalid native role diagnostic')
        found[current].append((label,values))
    if markers != list(range(count)):
        raise RuntimeError('missing, duplicate or reordered request marker')
    for entries in found.values():
        seen, decoded = set(), set()
        for label,values in entries:
            role = values['role']
            if label in ('generation','security'):
                if (label,role) in seen:
                    raise RuntimeError('duplicate native role start')
                seen.add((label,role))
            if label.endswith('_decode'):
                key = (label.removesuffix('_decode'),role)
                if key not in seen or key in decoded:
                    raise RuntimeError('orphan or duplicate native decode')
                decoded.add(key)
    return found


def native_outcome(kind, start, decode):
    if not start:
        return 'not_reached'
    if kind == 'generation' and start.get('status') != 0:
        return 'tokenization_error'
    if kind == 'security' and start.get('tokens',0) < 0:
        return 'tokenization_limit'
    if kind == 'generation' and start.get('tokens',0)+start.get('max',0) > start.get('context',0):
        return 'context_limit'
    if decode is None:
        return 'decode_not_reached'
    return 'decode_succeeded' if decode == 0 else 'decode_failed'


def route_observations(text, count, context):
    found = {index:{'general':{},'security':None,'guard':[]} for index in range(count)}
    current, markers = None, []
    general = re.compile(r'FDEC298 general role=(\d+) origin=(\w+) status=(\w+) attempts=(\d+)$')
    security = re.compile(r'FDEC298 security status=(ok|error)$')
    guard = re.compile(r'FDEC298 guard role=(\d+) general=(\d+) call=(\d+) tokens=(-?\d+) capacity=(\d+)$')
    for line in text.splitlines():
        mark = re.search(r'FDEC297 request index=(\d+)',line)
        if mark:
            current = int(mark.group(1))
            markers.append(current)
            if current not in found:
                raise RuntimeError('invalid route marker')
            continue
        match = general.search(line)
        if match:
            if current is None:
                raise RuntimeError('route observation without request')
            role,origin,status,attempts = match.groups()
            role,attempts = int(role),int(attempts)
            if (role not in (0,1) or role in found[current]['general']
                    or origin not in ('UncalibratedModel','SafeFallback','Error')
                    or status not in ('Classified','Unknown','Abstained','InputTooLong','Verification','Other')
                    or (origin == 'Error' and (status not in ('InputTooLong','Verification','Other') or attempts != 0))
                    or (origin != 'Error' and (status not in ('Classified','Unknown','Abstained') or not 1 <= attempts <= 3))):
                raise RuntimeError('invalid provider observation')
            found[current]['general'][role] = {'origin':origin,'status':status,'attempts':attempts}
            continue
        match = security.search(line)
        if match:
            if current is None or found[current]['security'] is not None:
                raise RuntimeError('invalid security observation')
            found[current]['security'] = match.group(1)
            continue
        match = guard.search(line)
        if match:
            if current is None:
                raise RuntimeError('guard observation without request')
            role,kind,call,tokens,capacity = map(int,match.groups())
            if (role not in (0,1,2) or kind != (0 if role == 2 else 1)
                    or call not in ((0,) if role == 2 else (0,1)) or capacity != context
                    or any(item['role'] == role and item['call'] == call for item in found[current]['guard'])
                    or tokens == -2147483648 or tokens < 0 and -tokens <= capacity
                    or tokens > capacity
                    or call == 1 and not any(item['role'] == role and item['call'] == 0 and item['tokens'] > 0 for item in found[current]['guard'])):
                raise RuntimeError('invalid guard observation')
            found[current]['guard'].append({'role':role,'general':kind,'call':call,'tokens':tokens,'capacity':capacity})
            continue
        if 'FDEC298 ' in line:
            raise RuntimeError('malformed route diagnostic')
    if markers != list(range(count)):
        raise RuntimeError('missing or reordered route markers')
    return found


def route_kind(entry):
    values = entry['general']
    if any(item['origin'] == 'Error' for item in values.values()):
        return 'provider_error'
    if set(values) != {0,1}:
        return 'incomplete'
    usable = {role:(item['origin'] == 'UncalibratedModel' and item['status'] == 'Classified'
                    and 1 <= item['attempts'] <= 3) for role,item in values.items()}
    if usable[0] and usable[1]:
        return 'both'
    if usable[0]:
        return 'first_only'
    if usable[1]:
        return 'second_only'
    return 'no_usable_provider'


def main():
    os.umask(0o077)
    if os.geteuid() != 0:
        raise RuntimeError('private root required')
    checked_read(Path('/root'), True)
    checked_read(ROOT, True)
    manifest_path = ROOT/'code-sha256.json'
    manifest = tracked(manifest_path)
    if hashlib.sha256(manifest).hexdigest() != CODE_MANIFEST_SHA:
        raise RuntimeError('code manifest identity changed')
    code = json.loads(manifest)
    if set(code) != {'controller.py','private_prepare.py','private_run.py','overlay.py','boundary_probe.rs','route_probe.rs'}:
        raise RuntimeError('unexpected code manifest')
    for name in ('controller.py','overlay.py','boundary_probe.rs','route_probe.rs'):
        if hashlib.sha256(tracked(ROOT/name)).hexdigest() != code[name]:
            raise RuntimeError('diagnostic code changed')
    prep = load_module(ROOT/'private_prepare.py', code['private_prepare.py'], 'fdec298_aggregate_prepare')
    runner = load_module(ROOT/'private_run.py', code['private_run.py'], 'fdec298_aggregate_runner')
    prep.private(ROOT, True)
    prep.private(manifest_path)
    prep.previous().load_old().load_old().load_common().isolation('fdec298v3-aggregate')
    quiet_stages()
    before = prep.verify()
    preparation = json.loads(tracked(ROOT/'preparation.json'))
    if preparation.get('inputs') != before:
        raise RuntimeError('prepared inputs changed')
    code_sha = prep.sha(manifest_path)
    for mode in MODES:
        proof_path = ROOT/(mode+'-terminal.json')
        result_path = ROOT/('preparation.json' if mode == 'prepare' else
                           'build-attestation.json' if mode == 'build' else mode+'-case.json')
        prep.private(proof_path)
        prep.private(result_path)
        proof = json.loads(tracked(proof_path))
        artifact_data = tracked(result_path)
        state = proof.get('state', {})
        if (proof.get('schema') != 'fdec298-terminal/v1' or proof.get('phase') != 'complete'
                or proof.get('mode') != mode or proof.get('unit') != 'fdec298v3-'+mode
                or proof.get('code_sha256') != code_sha or proof.get('artifact_sha256') != hashlib.sha256(artifact_data).hexdigest()
                or tuple(state.get(k) for k in FIELDS) != ('loaded','active','exited','success','1','0')
                or state.get('ControlGroup') not in ('','/system.slice/fdec298v3-'+mode+'.service')
                or os.path.lexists(ROOT/(mode+'-start-uncertain.json'))):
            raise RuntimeError('invalid terminal evidence')
    build_path = ROOT/'build-attestation.json'
    build = json.loads(tracked(build_path))
    if (build.get('schema') != 'fdec298-build/v1' or build.get('phase') != 'complete'
            or build.get('inputs') != before or build.get('test_only') is not True):
        raise RuntimeError('invalid build evidence')
    for mode in ('default','private'):
        item = build['builds'][mode]
        binary = Path(item['binary'])
        prep.private(binary)
        configuration = item['configuration']
        if (hashlib.sha256(tracked(binary)).hexdigest() != item['sha256']
                or hashlib.sha256(tracked(ROOT/(mode+'-build.log'))).hexdigest() != item['log_sha256']
                or hashlib.sha256(tracked(Path(configuration['cache']))).hexdigest() != configuration['cache_sha256']
                or hashlib.sha256(tracked(Path(configuration['flags']))).hexdigest() != configuration['flags_sha256']
                or runner.build_configuration(prep,ROOT/('target-'+mode),mode) != configuration):
            raise RuntimeError('build output changed')
    if hashlib.sha256(tracked(ROOT/'technical-test.log')).hexdigest() != build['technical_log_sha256']:
        raise RuntimeError('technical evidence changed')
    for name,key in (('route-test.log','route_log_sha256'),('normal-build.log','normal_log_sha256')):
        if hashlib.sha256(tracked(ROOT/name)).hexdigest() != build[key]:
            raise RuntimeError('additional test evidence changed')
    normal = runner.normal_library(prep,ROOT/'target-normal')
    if normal != {'path':build['normal_library'],'sha256':build['normal_library_sha256']}:
        raise RuntimeError('ordinary library changed')
    verifier = PACKAGE.parent/'verify_builds.py'
    identities = PACKAGE.parent/'source-identities.json'
    wrapper = PACKAGE/'fdemailclassifier/__init__.py'
    native = PACKAGE/'fdemailclassifier/_native.so'
    if (hashlib.sha256(tracked(verifier)).hexdigest() != 'bf4920be487594ef4965be9d95bfacd0e92379b8e03c158643b61d48cc16e4cb'
            or hashlib.sha256(tracked(identities)).hexdigest() != 'a7d539e258195cb6dbe9274246c52c27086cc76a1ee59c74c308302b5a9681b2'
            or hashlib.sha256(tracked(wrapper).replace(b'\r\n',b'\n')).hexdigest() != 'f9ce121a4499f6d039333d761c428a3a52c40c6a999af0e8e9bc7bf9fec319ab'):
        raise RuntimeError('result parser identity changed')
    tracked(native)
    subprocess.run(['/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8',
                    '/usr/bin/python3','-I','-B',str(verifier)], stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True,timeout=300)
    sys.path.insert(0,str(PACKAGE))
    import fdemailclassifier as fdec
    if Path(fdec.__file__).resolve() != wrapper or Path(fdec._native.__file__).resolve() != native:
        raise RuntimeError('unexpected strict result parser')
    corpus = json.loads(tracked(ROOT/'corpus.json'))['rows']
    runs = {}
    for mode in ('default','baseline','small'):
        case = json.loads(tracked(ROOT/(mode+'-case.json')))
        output = ROOT/('case-'+mode)/('default.jsonl' if mode == 'default' else 'profile-7.jsonl')
        log = ROOT/(mode+'-case.log')
        prep.private(output)
        prep.private(log)
        output_data, log_data = tracked(output), tracked(log)
        if (case.get('schema') != 'fdec298-case/v1' or case.get('phase') != 'complete'
                or case.get('mode') != mode or case.get('inputs') != before
                or case.get('build_sha256') != prep.sha(build_path)
                or case.get('binary_sha256') != build['builds']['default' if mode == 'default' else 'private']['sha256']
                or case.get('output_sha256') != hashlib.sha256(output_data).hexdigest()
                or case.get('log_sha256') != hashlib.sha256(log_data).hexdigest()
                or any(case.get('memory_events',{}).get(k) != 0 for k in ('oom','oom_kill','max'))):
            raise RuntimeError('case attestation mismatch')
        records = [json.loads(line) for line in output_data.splitlines()]
        count = 1 if mode == 'default' else 25
        if (len(records) != count+2 or records[0].get('kind') != 'start'
                or records[-1] != {'kind':'complete','requests':count,'snapshot_released':True}
                or records[0].get('mode') != ('default' if mode == 'default' else 'profile-7')
                or records[0].get('mask') != 7 or records[0].get('context') != (1280 if mode == 'small' else 2048)
                or records[0].get('threads') != 2 or records[0].get('test_authority') is not True
                or records[0].get('stub') is not False):
            raise RuntimeError('incomplete worker output')
        native_records = native_observations(log_data.decode('utf-8',errors='strict'),count)
        routes = route_observations(log_data.decode('utf-8',errors='strict'),count,1280 if mode == 'small' else 2048)
        valid, errors, calls, times = {}, 0, Counter(), []
        for index,row in enumerate(records[1:-1]):
            if (row.get('kind') != 'request' or row.get('index') != index or row.get('group') != corpus[index]['group']
                    or not finite(row.get('seconds')) or type(row.get('native_decode_calls')) is not int
                    or row['native_decode_calls'] not in (0,1,2)):
                raise RuntimeError('invalid worker request record')
            calls[row['native_decode_calls']] += 1
            native_calls = sum(label == 'generation_decode' for label,_ in native_records[index])
            if native_calls != row['native_decode_calls']:
                raise RuntimeError('native decode count differs from worker')
            times.append(row['seconds'])
            if row.get('outcome') == 'schema_valid':
                result = row.get('result')
                if not isinstance(result,dict) or fdec.parse_result(json.dumps(result,separators=(',',':'))) != result:
                    raise RuntimeError('invalid strict classification result')
                if mode != 'default' and (set(routes[index]['general']) != {0,1} or routes[index]['security'] != 'ok'):
                    raise RuntimeError('successful worker result lacks route observations')
                if mode != 'default':
                    guards = routes[index]['guard']
                    required = {(0,0),(0,1),(1,0),(1,1),(2,0)}
                    if {(g['role'],g['call']) for g in guards if g['tokens'] > 0} != required:
                        raise RuntimeError('successful result lacks validated guard observations')
                valid[index] = result
            elif row.get('outcome') == 'error' and isinstance(row.get('error'),str) and 'result' not in row:
                errors += 1
            else:
                raise RuntimeError('unaccounted request outcome')
        if mode == 'default' and (errors != 1 or records[1].get('error') != 'ClassificationFailed' or calls[0] != 1):
            raise RuntimeError('default control did not deny')
        short = records[1:min(count,24)+1]
        short_valid = sum(row['outcome'] == 'schema_valid' for row in short)
        short_errors = sum(row['outcome'] == 'error' for row in short)
        short_decisions = {group:{head:{state:sum(valid[i]['security'][head] == state
                            for i in valid if i < 24 and corpus[i]['group'] == group)
                            for state in STATES} for head in HEADS}
                           for group in ('ordinary','spam','phishing')}
        summary = {'valid':len(valid),'errors':errors,'unrun':count-len(valid)-errors,
                   'short_valid':short_valid,'short_errors':short_errors,
                   'short_unrun':len(short)-short_valid-short_errors,
                   'short_status_counts':dict(Counter(valid[i]['status'] for i in valid if i < 24)),
                   'short_security_by_intended_group':short_decisions,
                   'short_route_counts':dict(Counter(route_kind(routes[i]) for i in range(min(count,24)))),
                   'short_security_route_counts':dict(Counter(routes[i]['security'] or 'not_reached' for i in range(min(count,24)))),
                   'short_guard_overflows':sum(any(g['role'] in (0,1) and g['general'] == 1 and g['call'] == 0 and g['tokens'] < 0 for g in routes[i]['guard']) for i in range(min(count,24))),
                   'long_outcome':records[25].get('outcome') if count == 25 else None,
                   'long_status_private':valid[24]['status'] if 24 in valid else None,
                   'decode_calls':{str(n):calls[n] for n in (0,1,2)},
                   'median_short_seconds':round(statistics.median(times[:24]),3),
                   'long_seconds':round(times[24],3) if count == 25 else None,
                   'preparation_seconds':records[0]['preparation_seconds'],
                   'startup_seconds':records[0]['startup_seconds'],
                   'snapshot_bytes':records[0]['snapshot_bytes'],
                   'process_peak_rss_bytes':case['process_peak_rss_bytes'],
                   'cgroup_peak_bytes':case['cgroup_peak_bytes'], 'memory_events':case['memory_events']}
        runs[mode] = (summary,valid,native_records,routes)
    base, small = runs['baseline'], runs['small']
    prior_output = tracked(OLD/'case-small/profile-7.jsonl')
    if hashlib.sha256(prior_output).hexdigest() != before['previous']['prior_output_sha256']:
        raise RuntimeError('retained baseline output changed')
    prior_records = [json.loads(line) for line in prior_output.splitlines()]
    if (len(prior_records) != 27 or prior_records[0].get('context') != 2048
            or prior_records[-1] != {'kind':'complete','requests':25,'snapshot_released':True}):
        raise RuntimeError('retained baseline incomplete')
    prior_valid = {}
    for index,row in enumerate(prior_records[1:-1]):
        if row.get('index') != index or row.get('group') != corpus[index]['group']:
            raise RuntimeError('retained baseline input order changed')
        if row.get('outcome') == 'schema_valid':
            value = row.get('result')
            if not isinstance(value,dict) or fdec.parse_result(json.dumps(value,separators=(',',':'))) != value:
                raise RuntimeError('invalid retained baseline schema')
            prior_valid[index] = value
        elif row.get('outcome') != 'error':
            raise RuntimeError('invalid retained baseline outcome')
    prior_pairs = sorted(set(prior_valid) & set(base[1]))
    paired = sorted(set(base[1]) & set(small[1]))
    short_pairs = [i for i in paired if i < 24]
    transitions = {h:{left+' -> '+right:sum(base[1][i]['security'][h] == left and small[1][i]['security'][h] == right for i in short_pairs)
                      for left in STATES for right in STATES} for h in HEADS}
    result = {'schema':'fdec298-aggregate/v1','phase':'complete','test_only':True,'real_mail':False,
              'default_control':runs['default'][0], 'baseline':base[0],'small':small[0],
              'prior_vs_fresh_baseline':{'paired':len(prior_pairs),
                  'full_equal':sum(prior_valid[i] == base[1][i] for i in prior_pairs),
                  'security_equal':{h:sum(prior_valid[i]['security'][h] == base[1][i]['security'][h] for i in prior_pairs) for h in HEADS}},
              'comparison':{'paired':len(paired), 'full_equal':sum(base[1][i] == small[1][i] for i in paired),
                 'topics_equal':sum(set(base[1][i]['topics']) == set(small[1][i]['topics']) for i in paired),
                 'status_equal':sum(base[1][i]['status'] == small[1][i]['status'] for i in paired),
                 'priority_equal':sum(base[1][i]['priority'] == small[1][i]['priority'] for i in paired),
                 'suggested_action_equal':sum(base[1][i]['suggested_action'] == small[1][i]['suggested_action'] for i in paired),
                 'security_equal':{h:sum(base[1][i]['security'][h] == small[1][i]['security'][h] for i in paired) for h in HEADS},
                 'short_paired':len(short_pairs),'short_security_transitions':transitions,
                 'long_paired':24 in paired, 'long_full_equal':(base[1][24] == small[1][24]) if 24 in paired else None},
              'native_long':{},'route_long_private':{mode:runs[mode][3][24] for mode in ('baseline','small')}}
    for mode in ('baseline','small'):
        logs = runs[mode][2][24]
        roles = {}
        for role,kind in ((0,'generation'),(1,'generation'),(2,'security')):
            starts = [fields for label,fields in logs if label == kind and fields.get('role') == role]
            ends = [fields for label,fields in logs if label == kind+'_decode' and fields.get('role') == role]
            if len(starts) > 1 or len(ends) > 1:
                raise RuntimeError('ambiguous long role diagnostics')
            start = starts[0] if starts else {}
            tokens = [fields for label,fields in logs if label == 'tokenize' and fields.get('role') == role]
            decode = ends[0].get('status') if ends else None
            outcome = native_outcome(kind,start,decode)
            roles[str(role)] = {'outcome':outcome,'start':start,'tokenize':tokens,'decode_status':decode,
                'split_eligible':bool(decode == 0 and start.get('tokens',0) > start.get('ubatch',0))}
        result['native_long'][mode] = roles
    if prep.verify() != before:
        raise RuntimeError('inputs changed during aggregation')
    if runner.normal_library(prep,ROOT/'target-normal') != normal:
        raise RuntimeError('ordinary library changed during aggregation')
    for path, digest in list(OBSERVED.items()):
        if hashlib.sha256(checked_read(path)).hexdigest() != digest:
            raise RuntimeError('observed artifact changed during aggregation')
    quiet_stages()
    target = ROOT/'aggregate.json'
    prep.save(target, (json.dumps(result,sort_keys=True,separators=(',',':'))+'\n').encode())
    print('Private paired aggregate completed.')


if __name__ == '__main__':
    main()
