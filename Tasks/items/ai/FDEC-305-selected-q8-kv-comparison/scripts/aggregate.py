#!/usr/bin/env python3
"""Recount private case evidence into a protected aggregate only."""
import hashlib
import importlib.util
import json
import math
import os
import re
import subprocess
import stat
import sys
from collections import Counter
from pathlib import Path

ROOT = Path('/root/fdec305-selected-q8kv-20261206-v2')
PARSER_SOURCE = Path('/root/fdec272-release-20261205/source/bindings/python/python/fdemailclassifier')
PACKAGE = ROOT/'strict-parser'
MODES = ('technical-baseline','technical','deny','baseline-short','q8-short','baseline-long','q8-long')
STAGES = ('prepare','build')+MODES
FIELDS = ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus')
HEADS = ('spam','phishing','malware')

OBSERVED = {}
PUBLIC_LINKS = {}


def tracked(prep, path):
    data = prep.checked_read(path)
    digest = hashlib.sha256(data).hexdigest()
    if path in OBSERVED and OBSERVED[path] != digest:
        raise RuntimeError('protected artifact changed')
    OBSERVED[path] = digest
    return data


def tracked_public(path, links=1):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o022
            or path.resolve(strict=True) != path or info.st_nlink != links):
        raise RuntimeError('invalid public verifier artifact')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as file:
        opened = os.fstat(file.fileno())
        if (opened.st_dev,opened.st_ino,opened.st_nlink,opened.st_size) != (info.st_dev,info.st_ino,links,info.st_size):
            raise RuntimeError('public verifier artifact changed')
        data = file.read()
        after = os.fstat(file.fileno())
        if (after.st_dev,after.st_ino,after.st_nlink,after.st_size) != (opened.st_dev,opened.st_ino,links,opened.st_size):
            raise RuntimeError('public verifier artifact changed during read')
    digest = hashlib.sha256(data).hexdigest()
    if path in OBSERVED and OBSERVED[path] != digest:
        raise RuntimeError('public verifier artifact changed')
    OBSERVED[path] = digest
    PUBLIC_LINKS[path] = links
    return data


def load_prepare():
    import types
    def checked(path, directory=False):
        info = path.lstat()
        kind = stat.S_ISDIR if directory else stat.S_ISREG
        if (not kind(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077
                or path.resolve(strict=True) != path or (not directory and info.st_nlink != 1)):
            raise RuntimeError('invalid bootstrap object')
        if directory:
            return None
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        with os.fdopen(fd, 'rb') as file:
            opened = os.fstat(file.fileno())
            if (opened.st_dev,opened.st_ino,opened.st_nlink,opened.st_size) != (info.st_dev,info.st_ino,1,info.st_size):
                raise RuntimeError('bootstrap object changed')
            data = file.read()
            after = os.fstat(file.fileno())
            if (after.st_dev,after.st_ino,after.st_nlink,after.st_size) != (opened.st_dev,opened.st_ino,1,opened.st_size):
                raise RuntimeError('bootstrap object changed during read')
        return data
    checked(Path('/root'),True)
    checked(ROOT,True)
    manifest_data = checked(ROOT/'code-sha256.json')
    expected = os.environ.get('FDEC305_CODE_SHA','')
    if len(expected) != 64 or hashlib.sha256(manifest_data).hexdigest() != expected:
        raise RuntimeError('bootstrap manifest is not pinned')
    entries = json.loads(manifest_data)
    if set(entries) != {'prepare.py','run.py','overlay.py','probe.rs','aggregate.py'}:
        raise RuntimeError('unexpected bootstrap manifest')
    data = checked(ROOT/'prepare.py')
    if hashlib.sha256(data).hexdigest() != entries['prepare.py']:
        raise RuntimeError('prepare helper identity changed')
    module = types.ModuleType('fdec305_prepare')
    module.__file__ = str(ROOT/'prepare.py')
    exec(compile(data,module.__file__,'exec'),module.__dict__)
    module.code()
    return module


def prior_stage(prep, stage):
    artifact = ROOT/('preparation.json' if stage == 'prepare' else 'build.json' if stage == 'build' else stage+'-case.json')
    proof = ROOT/(stage+'-terminal.json')
    artifact_data = tracked(prep,artifact)
    data = json.loads(tracked(prep,proof))
    if (data.get('phase') != 'complete' or data.get('stage') != stage
            or data.get('artifact_sha256') != hashlib.sha256(artifact_data).hexdigest()
            or data.get('code_sha256') != hashlib.sha256(tracked(prep,ROOT/'code-sha256.json')).hexdigest()
            or tuple(data.get('state',{}).get(k) for k in FIELDS) != ('loaded','active','exited','success','1','0')):
        raise RuntimeError('invalid stage proof')


def cache_records(lines, build_name):
    cache_lines = [line for line in lines if 'FDEC305 cache ' in line]
    observed = []
    for line in cache_lines:
        match = re.fullmatch(r'FDEC305 cache role=(\d+) flags=(-?\d+) ubatch=(\d+)', line)
        if not match:
            raise RuntimeError('malformed cache observation')
        role, flags, ubatch = map(int, match.groups())
        mask = 24 if build_name == 'baseline' else 7
        if flags < 0 or flags & mask != mask or ubatch != 512:
            raise RuntimeError('invalid effective cache')
        observed.append({'role':role,'flags':flags,'ubatch':ubatch})
    if sorted(x['role'] for x in observed) != [0,1,2]:
        raise RuntimeError('incomplete cache evidence')
    return observed


def records(log, indices):
    result = {index:{'phases':[],'roles':{},'guards':{},'decodes':{},'generation':{}} for index in indices}
    seen = []
    current, phase = None, None
    pattern = re.compile(r'FDEC305 (?:(request|guard|decode|generation) |(phase|role)=)(.*)$')
    for line in log.splitlines():
        match = pattern.search(line)
        if not match:
            if 'FDEC305 ' in line:
                raise RuntimeError('malformed telemetry')
            continue
        separated, attached, text = match.groups()
        label = separated or attached
        if attached:
            text = attached + '=' + text
        values = {}
        for field in text.split():
            key, sep, value = field.partition('=')
            if not sep or key in values:
                raise RuntimeError('malformed telemetry fields')
            values[key] = value
        if label == 'request':
            if set(values) != {'index'}:
                raise RuntimeError('bad request marker')
            current = int(values['index'])
            if current not in result or current in seen:
                raise RuntimeError('unexpected request index')
            seen.append(current)
            phase = None
            continue
        if current is None:
            raise RuntimeError('telemetry outside request')
        item = result[current]
        if label == 'phase':
            name = values.get('phase')
            expected = {
                'first_begin':{'phase','context'}, 'first_end':{'phase','context','context_error'},
                'large_open_begin':{'phase','owners'}, 'large_open_done':{'phase','owners','millis'},
                'retry_begin':{'phase','context'}, 'retry_end':{'phase','context_error'},
                'restore_begin':{'phase','owners'}, 'restore_done':{'phase','owners','context','millis'},
            }
            if name not in expected or set(values) != expected[name]:
                raise RuntimeError('bad phase record')
            if name == 'first_begin':
                phase = 'first'
            elif name == 'retry_begin':
                phase = 'retry'
            elif name in ('first_end','retry_end'):
                phase = None
            item['phases'].append(values)
            continue
        if phase not in ('first','retry'):
            raise RuntimeError('role telemetry outside phase')
        if label == 'role':
            role = int(values.get('role','-1'))
            if role in (0,1):
                if set(values) != {'role','kind','outcome','status','attempts'} or values['kind'] != 'general':
                    raise RuntimeError('bad general route')
                if (values['outcome'] not in ('UncalibratedModel','SafeFallback','error')
                        or not values['attempts'].isdigit() or int(values['attempts']) not in range(4)
                        or (values['outcome'] == 'error') != (values['attempts'] == '0')):
                    raise RuntimeError('bad origin or attempts')
            elif role == 2:
                if (set(values) != {'role','kind','outcome'} or values['kind'] != 'security'
                        or values['outcome'] not in ('ok','context','verification','classifier')):
                    raise RuntimeError('bad security route')
            else:
                raise RuntimeError('bad role')
            key = (phase,role)
            if key in item['roles']:
                raise RuntimeError('duplicate route')
            item['roles'][key] = values
        elif label == 'guard':
            if set(values) != {'role','general','tokens','capacity'}:
                raise RuntimeError('bad guard record')
            role = int(values['role'])
            if role not in (0,1,2) or int(values['general']) != int(role != 2):
                raise RuntimeError('bad guard role')
            tokens, capacity = int(values['tokens']), int(values['capacity'])
            if capacity <= 0 or tokens == 0 or tokens == -2147483648 or tokens > capacity or (tokens < 0 and -tokens <= capacity):
                raise RuntimeError('invalid native guard count')
            item['guards'].setdefault((phase,role),[]).append(values)
        elif label == 'generation':
            if set(values) != {'role','tokens','context','reserve'}:
                raise RuntimeError('bad generation record')
            role = int(values['role'])
            if (role not in (0,1) or (phase,role) in item['generation']
                    or int(values['tokens']) <= 0 or int(values['context']) <= 0 or int(values['reserve']) != 512):
                raise RuntimeError('invalid generation')
            item['generation'][(phase,role)] = values
        elif label == 'decode':
            role = int(values.get('role','-1'))
            expected = {'role','kind','status','tokens','context'} if role == 2 else {'role','kind','status'}
            if set(values) != expected or role not in (0,1,2) or values['kind'] != ('security' if role == 2 else 'general'):
                raise RuntimeError('bad decode record')
            int(values['status'])
            if role == 2 and (int(values['tokens']) <= 0 or int(values['context']) <= 0):
                raise RuntimeError('bad security decode counts')
            key = (phase,role)
            if key in item['decodes']:
                raise RuntimeError('duplicate decode')
            item['decodes'][key] = values
    if seen != indices:
        raise RuntimeError('missing or reordered request markers')
    return result


def phase_names(trace):
    return [record['phase'] for record in trace['phases']]


def check_technical(log, row):
    lines = [line for line in log.splitlines() if 'FDEC305 cache ' not in line]
    trace = records('\n'.join(lines),[0])[0]
    check_result_trace('technical',row,trace)
    for role in (0,1):
        key = ('first',role)
        if (len(trace['guards'].get(key,[])) != 2 or
                any(int(item['tokens']) <= 0 for item in trace['guards'][key]) or
                trace['decodes'].get(key,{}).get('status') != '0' or
                trace['roles'].get(key,{}).get('outcome') not in ('UncalibratedModel','SafeFallback')):
            raise RuntimeError('technical general route did not execute')


def check_result_trace(mode, row, trace):
    phases = trace['phases']
    names = phase_names(trace)
    if names[:2] != ['first_begin','first_end']:
        raise RuntimeError('missing first phase')
    expected_context = '2048'
    if phases[0]['context'] != expected_context or phases[1]['context'] != expected_context:
        raise RuntimeError('wrong first context')
    if phases[1]['context_error'] not in ('true','false'):
        raise RuntimeError('bad context signal')
    if names != ['first_begin','first_end']:
        raise RuntimeError('unexpected phase sequence')
    general_count = sum(1 for (phase,role),value in trace['decodes'].items() if role in (0,1))
    if general_count != row['native_decode_calls']:
        raise RuntimeError('decode counter mismatch')
    for (phase,role),guard in trace['guards'].items():
        context = 2048 if phase == 'retry' else int(expected_context)
        if any(int(v['capacity']) != context for v in guard):
            raise RuntimeError('guard context mismatch')
    for (phase,role),value in trace['generation'].items():
        context = 2048 if phase == 'retry' else int(expected_context)
        if int(value['context']) != context or int(value['reserve']) != 512:
            raise RuntimeError('generation reservation mismatch')
    if row['outcome'] == 'schema_valid':
        final = 'retry' if 'retry_begin' in names else 'first'
        for role in (0,1,2):
            if (final,role) not in trace['roles']:
                raise RuntimeError('valid result lacks a role outcome')
            required = 1 if role == 2 else 2
            if len(trace['guards'].get((final,role),[])) != required or any(int(v['tokens']) <= 0 for v in trace['guards'][(final,role)]):
                raise RuntimeError('valid result lacks completed guards')
            outcome = trace['roles'][(final,role)]['outcome']
            if outcome in ('error','context','verification','classifier','backend'):
                raise RuntimeError('valid result contains failed role')
            # A selected usable general output or a security decision requires
            # a completed native decode. A general SafeFallback can still be
            # composed with the other provider; retain rather than hide it.
            if role == 2 or outcome == 'UncalibratedModel':
                if (final,role) not in trace['decodes'] or trace['decodes'][(final,role)]['status'] != '0':
                    raise RuntimeError('selected result lacks successful native decode')
        if trace['roles'][(final,2)]['outcome'] != 'ok':
            raise RuntimeError('valid result lacks security completion')
    return names


def main():
    os.umask(0o077)
    if os.geteuid() != 0 or sys.argv[1:]:
        raise RuntimeError('invalid aggregation request')
    prep = load_prepare()
    group = prep.old().previous().load_old().load_old().load_common().isolation('fdec305-v2-aggregate')
    before = prep.verify()
    for stage in STAGES:
        prior_stage(prep,stage)
    build_path = ROOT/'build.json'
    build_data = tracked(prep,build_path)
    build_sha = hashlib.sha256(build_data).hexdigest()
    build = json.loads(build_data)
    if build.get('phase') != 'complete' or build.get('inputs') != before:
        raise RuntimeError('invalid build record')
    for name in ('default','baseline','q8'):
        item = build['builds'][name]
        binary = Path(item['binary'])
        binary_data = tracked(prep,binary)
        build_log = tracked(prep,ROOT/(name+'-build.log'))
        if hashlib.sha256(binary_data).hexdigest() != item['sha256'] or hashlib.sha256(build_log).hexdigest() != item['log_sha256']:
            raise RuntimeError('build changed')
    normal = Path(build['normal']['path'])
    normal_data = tracked_public(normal,2)
    if (hashlib.sha256(normal_data).hexdigest() != build['normal']['sha256'] or b'FDEC305 ' in normal_data
            or hashlib.sha256(tracked(prep,ROOT/'normal-build.log')).hexdigest() != build['normal_log_sha256']):
        raise RuntimeError('ordinary library evidence changed')
    # These are the separately published FDEC-274 parser identities, not
    # a mutable checksum stored next to the executable being checked. Copy
    # the exact checked bytes into a fresh root-private import directory.
    parser = PACKAGE/'fdemailclassifier'
    parser.mkdir(mode=0o700,parents=True,exist_ok=False)
    for name,expected in (('_native.so','142f60f9cda494ea162a4999709e5f6e97481bee69a62ed024ccb21e3a7f34a9'),
                          ('__init__.py','051668acdd1adfc14fe1ea0fa9159d7f914fa9a11bbf8f9f7c42fbe061d94b9a')):
        data = (PARSER_SOURCE/name).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise RuntimeError('strict parser identity changed')
        prep.save(parser/name,data)
        if hashlib.sha256(tracked_public(parser/name)).hexdigest() != expected:
            raise RuntimeError('strict parser copy changed')
    wrapper = parser/'__init__.py'
    native = parser/'_native.so'
    sys.path.insert(0,str(PACKAGE))
    import fdemailclassifier as fdec
    if (Path(fdec.__file__).resolve() != wrapper or Path(fdec._native.__file__).resolve() != native
            or any(name.startswith('_synthetic_') for name in dir(fdec._native))):
        raise RuntimeError('unexpected strict result parser')
    tracked_public(native)
    corpus = json.loads(tracked(prep,ROOT/'corpus.json'))['rows']
    results = {}
    for mode in MODES:
        case_path, output_path, log_path = ROOT/(mode+'-case.json'), ROOT/('case-'+mode)/'results.jsonl', ROOT/(mode+'-case.log')
        case_data, output_data, log_data = (tracked(prep,path) for path in (case_path,output_path,log_path))
        case = json.loads(case_data)
        build_name = 'default' if mode == 'deny' else 'baseline' if mode in ('technical-baseline','baseline-short','baseline-long') else 'q8'
        binary = build['builds'][build_name]
        if (case.get('phase') != 'complete' or case.get('mode') != mode or case.get('inputs') != before
                or case.get('build_sha256') != build_sha or case.get('binary_sha256') != binary['sha256']
                or case.get('output_sha256') != hashlib.sha256(output_data).hexdigest() or case.get('log_sha256') != hashlib.sha256(log_data).hexdigest()
                or any(case.get('memory_events',{}).get(key) != 0 for key in ('oom','oom_kill','max'))):
            raise RuntimeError('case attestation invalid')
        indices = list(range(24)) if mode in ('baseline-short','q8-short') else [24] if mode in ('baseline-long','q8-long') else [0]
        rows = [json.loads(line) for line in output_data.splitlines()]
        if (len(rows) != len(indices)+2 or rows[0].get('kind') != 'start' or rows[0].get('mode') != mode
                or rows[0].get('stub') is not False or rows[-1] != {'kind':'complete','requests':len(indices),'snapshot_released':True}
                or [row.get('index') for row in rows[1:-1]] != indices):
            raise RuntimeError('incomplete output')
        log_lines = log_data.decode('utf-8').splitlines()
        observed = cache_records(log_lines,build_name)
        if observed != case.get('cache_observations'):
            raise RuntimeError('incomplete cache evidence')
        traces = records('\n'.join(line for line in log_lines if 'FDEC305 cache ' not in line),indices)
        valid, errors, route, times, role_outcomes, error_kinds = {}, 0, Counter(), [], Counter(), Counter()
        for row,index in zip(rows[1:-1],indices):
            if (row.get('kind') != 'request' or row.get('group') != corpus[index]['group']
                    or type(row.get('native_decode_calls')) is not int or row['native_decode_calls'] < 0
                    or type(row.get('seconds')) not in (float,int) or not math.isfinite(row['seconds']) or row['seconds'] < 0
                    or type(row.get('rss_kib')) is not int or type(row.get('hwm_kib')) is not int):
                raise RuntimeError('bad request record')
            check_result_trace(mode,row,traces[index])
            times.append(row['seconds'])
            if row.get('outcome') == 'schema_valid':
                value = row.get('result')
                if not isinstance(value,dict) or fdec.parse_result(json.dumps(value,separators=(',',':'))) != value:
                    raise RuntimeError('strict result schema invalid')
                valid[index] = value
            elif row.get('outcome') == 'error' and isinstance(row.get('error'),str) and 'result' not in row:
                errors += 1
                message = row['error'].lower()
                category = 'timeout' if 'timeout' in message or 'deadline' in message else 'submit' if message.startswith('submit:') else 'wait' if message.startswith('wait:') else 'composition' if message == 'composition' else 'other'
                error_kinds[category] += 1
            else:
                raise RuntimeError('unaccounted output')
            trace = traces[index]
            final = 'retry' if 'retry_begin' in phase_names(trace) else 'first'
            roles = trace['roles']
            for role in (0,1,2):
                value = roles.get((final,role),{})
                role_outcomes[str(role)+':'+value.get('outcome','omitted')+':'+value.get('status','none')+':'+value.get('attempts','none')] += 1
            usable = [roles.get((final,role),{}).get('outcome') == 'UncalibratedModel' and
                      roles.get((final,role),{}).get('status') == 'Classified' for role in (0,1)]
            route['both' if all(usable) else 'first_only' if usable[0] else 'second_only' if usable[1] else 'no_usable'] += 1
        results[mode] = {'case':case,'rows':rows,'valid':valid,'errors':errors,'error_kinds':dict(error_kinds),'route':dict(route),'role_outcomes':dict(role_outcomes),'times':times,'traces':traces}
    deny = results['deny']
    deny_trace = deny['traces'][0]
    if (deny['errors'] != 1 or deny['rows'][1]['native_decode_calls'] != 0
            or deny_trace['roles'].get(('first',0),{}).get('status') != 'backend'
            or deny_trace['guards'] or deny_trace['decodes']):
        raise RuntimeError('default tuple denial was not observed')
    positive = results['q8-short']['traces'][0]
    if (len(positive['guards'].get(('first',0),[])) != 2
            or any(int(v['tokens']) <= 0 for v in positive['guards'][('first',0)])
            or ('first',0) not in positive['decodes']):
        raise RuntimeError('qualified same-input positive guard control failed')
    for mode in ('technical-baseline','technical'):
        data = tracked(prep,ROOT/(mode+'-security.log'))
        if (hashlib.sha256(data).hexdigest() != results[mode]['case']['technical_log_sha256']
                or '1 passed; 0 failed' not in data.decode('utf-8',errors='replace')):
            raise RuntimeError('technical security preflight incomplete')
        check_technical((ROOT/(mode+'-case.log')).read_text(encoding='utf-8'),results[mode]['rows'][1])
    small, large = results['baseline-short'], results['q8-short']
    paired = sorted(set(small['valid']) & set(large['valid']))
    comparison = {'paired':len(paired), 'full_equal':sum(small['valid'][i] == large['valid'][i] for i in paired),
                  'topics_equal':sum(set(small['valid'][i]['topics']) == set(large['valid'][i]['topics']) for i in paired),
                  'status_equal':sum(small['valid'][i]['status'] == large['valid'][i]['status'] for i in paired),
                  'priority_equal':sum(small['valid'][i]['priority'] == large['valid'][i]['priority'] for i in paired),
                  'suggested_action_equal':sum(small['valid'][i]['suggested_action'] == large['valid'][i]['suggested_action'] for i in paired),
                  'security_equal':{head:sum(small['valid'][i]['security'][head] == large['valid'][i]['security'][head] for i in paired) for head in HEADS}}
    states = ('clear','flagged','unknown')
    comparison['security_transitions'] = {
        head:{left+' -> '+right:sum(small['valid'][i]['security'][head] == left and large['valid'][i]['security'][head] == right for i in paired)
              for left in states for right in states}
        for head in HEADS
    }
    comparison['unpaired'] = 24-len(paired)
    long_pair = 24 in results['baseline-long']['valid'] and 24 in results['q8-long']['valid']
    long_fields = None
    if long_pair:
        left, right = results['baseline-long']['valid'][24], results['q8-long']['valid'][24]
        long_fields = {key:left[key] == right[key] for key in ('status','topics','priority','suggested_action')}
        long_fields['security'] = {head:left['security'][head] == right['security'][head] for head in HEADS}
    import statistics
    summaries = {}
    for mode in MODES:
        item = results[mode]
        summaries[mode] = {'valid':len(item['valid']),'errors':item['errors'],'error_kinds':item['error_kinds'],'unrun':0,'routes':item['route'],'role_outcomes':item['role_outcomes'],
            'median_seconds':statistics.median(item['times']), 'elapsed_seconds':item['case']['elapsed_seconds'],
            'preparation_seconds':item['rows'][0]['preparation_seconds'],
            'startup_seconds':item['rows'][0]['startup_seconds'],
            'maximum_request_rss_kib':max(row['rss_kib'] for row in item['rows'][1:-1]),
            'maximum_request_hwm_kib':max(row['hwm_kib'] for row in item['rows'][1:-1]),
            'child_peak_rss_bytes':item['case']['metrics']['child_peak_rss_bytes'],
            'cgroup_peak_bytes':item['case']['cgroup_peak_bytes'], 'memory_events':item['case']['memory_events']}
    aggregate = {'schema':'fdec305-aggregate/v1','phase':'complete','test_only':True,'real_mail':False,
        'runs':summaries,'short_comparison':comparison,'long_comparison':{'paired':long_pair,
        'full_equal':results['baseline-long']['valid'][24] == results['q8-long']['valid'][24] if long_pair else None, 'field_equal':long_fields},
        'cache_observations':{mode:results[mode]['case']['cache_observations'] for mode in MODES}}
    if prep.verify() != before or hashlib.sha256(tracked(prep,build_path)).hexdigest() != build_sha:
        raise RuntimeError('protected inputs changed during aggregation')
    for path, digest in list(OBSERVED.items()):
        data = tracked_public(path,PUBLIC_LINKS[path]) if path in PUBLIC_LINKS else tracked(prep,path)
        if hashlib.sha256(data).hexdigest() != digest:
            raise RuntimeError('observed artifact changed during aggregation')
    prep.save(ROOT/'aggregate.json',(json.dumps(aggregate,sort_keys=True,separators=(',',':'))+'\n').encode())
    if any(int(value) != 0 for key,value in (line.split() for line in (group/'memory.events').read_text().splitlines()) if key in ('oom','oom_kill','max')):
        raise RuntimeError('aggregation resource failure')
    print('Private aggregate completed.')


if __name__ == '__main__':
    main()
