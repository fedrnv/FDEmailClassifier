#!/usr/bin/env python3
"""Recount protected results; publish only anonymous grouped totals."""
import hashlib
import json
import math
import os
import stat
import statistics
import subprocess
import sys
import types
from collections import Counter
from pathlib import Path

ROOT = Path('/root/fdec294-q8-worker-20261206')
OLD = Path('/root/fdec280-full-v4-20261205')
GROUPS = ('ordinary', 'spam', 'phishing')
HEADS = ('spam', 'phishing', 'malware')
OBSERVED = {}

def private(path, directory=False):
    info = path.lstat(); kind = stat.S_ISDIR if directory else stat.S_ISREG
    published_verifier = path in (Path('/root/fdec279-private-v3-20261205/verify_builds.py'),
                                  Path('/root/fdec279-private-v3-20261205/source-identities.json'))
    forbidden_mode = 0o022 if published_verifier else 0o077
    if (not kind(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & forbidden_mode
            or path.resolve(strict=True) != path or (not directory and info.st_nlink != 1)):
        raise RuntimeError('invalid private object')

def sha(path):
    private(path)
    fd = os.open(path, os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as file: value = hashlib.file_digest(file,'sha256').hexdigest()
    if path in OBSERVED and OBSERVED[path] != value: raise RuntimeError('observed file changed')
    OBSERVED[path] = value
    return value

def read(path):
    private(path)
    fd = os.open(path, os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as file: data = file.read()
    value = hashlib.sha256(data).hexdigest()
    if path in OBSERVED and OBSERVED[path] != value: raise RuntimeError('observed file changed')
    OBSERVED[path] = value
    return data

def finite(value, positive=False):
    return (not isinstance(value,bool) and isinstance(value,(int,float)) and math.isfinite(value)
            and (value > 0 if positive else value >= 0))

def main():
    os.umask(0o077)
    if os.geteuid() != 0: raise RuntimeError('private root required')
    sys.dont_write_bytecode = True
    def load(path):
        return json.loads(read(path))
    package = Path('/root/fdec279-private-v3-20261205/pkg-private')
    for directory in (Path('/root'), ROOT, OLD, OLD/'cases', package.parent, package, package/'fdemailclassifier'):
        private(directory, True)
    prepare_path = ROOT/'prepare.py'
    prepare_data = read(prepare_path)
    if hashlib.sha256(prepare_data).hexdigest() != '71227502bf7fcaec8501a3e9731f452bc069726125cda969e76af6543b47c0d6':
        raise RuntimeError('preparation verifier changed')
    prepare = types.ModuleType('fdec294_aggregate_prepare'); prepare.__file__ = str(prepare_path)
    exec(compile(prepare_data,str(prepare_path),'exec'),prepare.__dict__)
    prepare.load_old().load_common().isolation('fdec294-aggregate')
    inputs_before = prepare.verify()
    wrapper = package/'fdemailclassifier/__init__.py'; native = package/'fdemailclassifier/_native.so'
    private(wrapper); private(native)
    verifier = package.parent/'verify_builds.py'; identities = package.parent/'source-identities.json'
    if (sha(verifier) != 'bf4920be487594ef4965be9d95bfacd0e92379b8e03c158643b61d48cc16e4cb'
            or sha(identities) != 'a7d539e258195cb6dbe9274246c52c27086cc76a1ee59c74c308302b5a9681b2'
            or hashlib.sha256(read(wrapper).replace(b'\r\n',b'\n')).hexdigest() != 'f9ce121a4499f6d039333d761c428a3a52c40c6a999af0e8e9bc7bf9fec319ab'):
        raise RuntimeError('validator source mismatch')
    subprocess.run(['/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8',
                    '/usr/bin/python3','-I','-B',str(verifier)],stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True,timeout=300)
    before = load(OLD/'verification-before-final.json'); after = load(OLD/'verification-after.json')
    keys = ('corpus_sha256','runtime_sha256','wrapper_raw_sha256','wrapper_normalized_sha256','manifest_sha256')
    if (before.get('stage') != 'before' or after.get('stage') != 'after'
            or before.get('phase') != 'complete' or after.get('phase') != 'complete'
            or any(before.get(k) != after.get(k) for k in keys)
            or sha(native) != before['runtime_sha256'] or sha(wrapper) != before['wrapper_raw_sha256']
            or sha(OLD/'cases/Q8.json') != after['case_sha256']['Q8']
            or sha(ROOT/'corpus.json') != before['corpus_sha256']):
        raise RuntimeError('baseline identity mismatch')
    sys.path.insert(0, str(package))
    import fdemailclassifier as fdec
    if Path(fdec.__file__).resolve() != wrapper or Path(fdec._native.__file__).resolve() != native:
        raise RuntimeError('unexpected parser')
    corpus = load(ROOT/'corpus.json'); rows = corpus['rows']
    if (corpus.get('schema') != 'fdec-artificial-safety-smoke/v1' or corpus.get('source') != 'newly_invented'
            or len(rows) != 24 or [r['index'] for r in rows] != list(range(24))
            or any(sum(r['group'] == g for r in rows) != 8 for g in GROUPS)):
        raise RuntimeError('corpus inventory mismatch')
    build = ROOT/'build-attestation.json'; build_data = load(build); build_sha = sha(build)
    if (build_data.get('schema') != 'fdec294-build/v1' or build_data.get('phase') != 'complete'
            or build_data.get('source_revision') != '94d0506' or build_data.get('test_only') is not True
            or build_data.get('inputs') != inputs_before or set(build_data.get('builds',{})) != {'default','private'}):
        raise RuntimeError('build identity mismatch')
    for mode, count in (('default',0),('private',3)):
        item = build_data['builds'][mode]; binary = Path(item['binary']); log = ROOT/(mode+'-build.log')
        private(binary); private(log)
        if (binary.parent != ROOT/('target-'+mode)/'release/deps' or not binary.name.startswith('fdemailclassifier_core-')
                or item.get('qualified_identity_count') != count or sha(binary) != item.get('sha256')
                or sha(log) != item.get('log_sha256')):
            raise RuntimeError('build artifact mismatch')
    runner = ROOT/'run_case.py'; private(runner); runner_sha = sha(runner)
    def verify_mode(mode, mask):
        case_path = ROOT/(mode+'-case.json'); output = ROOT/(mode+'.jsonl'); terminal_path = ROOT/(mode+'-terminal.json')
        case = load(case_path); terminal = load(terminal_path); private(output)
        if (case.get('schema') != 'fdec294-case/v1' or case.get('phase') != 'complete'
                or case.get('mode') != mode or case.get('mask') != mask or case.get('test_only') is not True
                or case.get('real_mail') is not False or case.get('output_sha256') != sha(output)
                or case.get('inputs') != inputs_before
                or case.get('binary_sha256') != build_data['builds']['default' if mask == 0 else 'private']['sha256']
                or case.get('build_attestation_sha256') != build_sha
                or terminal.get('schema') != 'fdec294-terminal/v1' or terminal.get('phase') != 'complete'
                or terminal.get('unit') != 'fdec294-case-'+mode or terminal.get('case_sha256') != sha(case_path)
                or terminal.get('output_sha256') != sha(output) or terminal.get('runner_sha256') != runner_sha
                or terminal.get('build_attestation_sha256') != build_sha):
            raise RuntimeError('case attestation mismatch')
        state = terminal['state']
        if tuple(state.get(k) for k in ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus')) != ('loaded','active','exited','success','1','0'):
            raise RuntimeError('case unit failed')
        group_name = '/system.slice/fdec294-case-'+mode+'.service'
        if state.get('ControlGroup') not in ('',group_name) or os.path.lexists(ROOT/(mode+'-start-uncertain.json')):
            raise RuntimeError('case requires reconciliation')
        group_path = Path('/sys/fs/cgroup')/group_name.lstrip('/')
        if group_path.exists():
            events = dict(line.split() for line in (group_path/'cgroup.events').read_text().splitlines())
            if events.get('populated') != '0': raise RuntimeError('case still running')
        for suffix, key in (('-stdout.log','stdout_sha256'),('-stderr.log','stderr_sha256')):
            log = ROOT/(mode+suffix); private(log)
            if sha(log) != case.get(key): raise RuntimeError('case log changed')
        records = [json.loads(line) for line in read(output).splitlines()]
        expected = 1 if mask == 0 else 24
        if (len(records) != expected+2 or records[0].get('kind') != 'start'
                or records[-1] != {'kind':'complete','requests':expected,'snapshot_released':True}):
            raise RuntimeError('incomplete case')
        start = records[0]
        if (start.get('mode') != mode or start.get('mask') != (7 if mask == 0 else mask)
                or start.get('context') != 2048 or start.get('threads') != 2
                or start.get('test_authority') is not True or start.get('stub') is not False):
            raise RuntimeError('invalid case parameters')
        for key in ('preparation_seconds','startup_seconds'):
            if not finite(start.get(key)): raise RuntimeError('invalid startup timing')
        for value in (start.get('snapshot_bytes'),case.get('process_peak_rss_bytes'),case.get('cgroup_peak_bytes')):
            if isinstance(value,bool) or not isinstance(value,int) or value <= 0: raise RuntimeError('invalid byte metric')
        if not finite(case.get('elapsed_seconds'),True): raise RuntimeError('invalid elapsed time')
        if (not isinstance(case.get('memory_events'),dict)
                or any(type(case['memory_events'].get(k)) is not int or case['memory_events'][k] != 0 for k in ('oom','oom_kill','max'))):
            raise RuntimeError('memory limit event')
        valid = {}; errors = 0; calls = Counter(); timings = []; valid_timings = []
        for i, observation in enumerate(records[1:-1]):
            seconds = observation.get('seconds'); decode = observation.get('native_decode_calls')
            if (observation.get('kind') != 'request' or observation.get('index') != i
                    or observation.get('group') != rows[i]['group'] or isinstance(seconds,bool)
                    or not finite(seconds) or seconds > 3600
                    or isinstance(decode,bool) or not isinstance(decode,int) or not 0 <= decode <= 2):
                raise RuntimeError('invalid request record')
            calls[decode] += 1; timings.append(seconds)
            if observation.get('outcome') == 'schema_valid':
                result = observation.get('result')
                if not isinstance(result,dict) or fdec.parse_result(json.dumps(result,separators=(',',':'))) != result:
                    raise RuntimeError('invalid classification schema')
                valid[i] = result
                valid_timings.append(seconds)
            elif observation.get('outcome') == 'error' and isinstance(observation.get('error'),str) and 'result' not in observation:
                errors += 1
            else: raise RuntimeError('invalid request outcome')
        if mask == 0 and (errors != 1 or calls[0] != 1 or records[1].get('error') != 'ClassificationFailed'):
            raise RuntimeError('default control failed')
        decisions = {}
        for group in GROUPS:
            indexes = [i for i in valid if rows[i]['group'] == group]
            decisions[group] = {head:{d:sum(valid[i]['security'][head] == d for i in indexes)
                                      for d in ('flagged','clear','unknown')} for head in HEADS}
        counts = Counter(v['status'] for v in valid.values())
        summary = {'schema_valid':len(valid), 'errors':errors, 'unrun':expected-len(valid)-errors,
                   'native_decode_calls_per_request':{str(i):calls[i] for i in (0,1,2)},
                   'status_counts':dict(counts), 'decisions_by_intended_group':decisions,
                   'median_all_attempts_seconds':round(statistics.median(timings),3) if timings else None,
                   'median_schema_valid_seconds':round(statistics.median(valid_timings),3) if valid_timings else None,
                   'preparation_seconds':start['preparation_seconds'], 'startup_seconds':start['startup_seconds'],
                   'snapshot_bytes':start['snapshot_bytes'], 'elapsed_seconds':case['elapsed_seconds'],
                   'process_peak_rss_bytes':case['process_peak_rss_bytes'], 'unit_cgroup_peak_bytes':case['cgroup_peak_bytes'],
                   'memory_events':case['memory_events']}
        return summary, valid
    control, _ = verify_mode('default',0)
    profiles = {}; full = {}
    for mask in range(1,8):
        profiles[str(mask)], current = verify_mode('profile-'+str(mask),mask)
        if mask == 7: full = current
    baseline = load(OLD/'cases/Q8.json')
    if (baseline.get('format') != 'Q8' or baseline.get('phase') != 'complete' or baseline.get('test_authority') is not True
            or baseline.get('real_mail') is not False or baseline.get('corpus_sha256') != before['corpus_sha256']):
        raise RuntimeError('baseline scope mismatch')
    if not isinstance(baseline.get('observations'),list) or len(baseline['observations']) != 24:
        raise RuntimeError('baseline inventory mismatch')
    valid_baseline = {}
    for i, observation in enumerate(baseline['observations']):
        if observation.get('index') != i or observation.get('group') != rows[i]['group']:
            raise RuntimeError('baseline order mismatch')
        if observation.get('outcome') == 'schema_valid':
            result = observation['result']
            if fdec.parse_result(json.dumps(result,separators=(',',':'))) != result: raise RuntimeError('baseline schema mismatch')
            valid_baseline[i] = result
        else: raise RuntimeError('baseline outcome mismatch')
    common = sorted(set(full) & set(valid_baseline)); pairs = [(valid_baseline[i], full[i]) for i in common]
    comparison = {'paired_schema_valid':len(common), 'whole_result_equal':sum(a == b for a,b in pairs),
                  'topic_set_equal':sum(set(a['topics']) == set(b['topics']) for a,b in pairs)}
    for field in ('status','priority','suggested_action'):
        comparison[field+'_equal'] = sum(a[field] == b[field] for a,b in pairs)
    comparison['security_transitions'] = {}
    for head in HEADS:
        counts = Counter((a['security'][head],b['security'][head]) for a,b in pairs)
        comparison['security_transitions'][head] = {a+' -> '+b:counts[a,b] for a in ('flagged','clear','unknown') for b in ('flagged','clear','unknown')}
    if prepare.verify() != inputs_before or sha(build) != build_sha or sha(runner) != runner_sha:
        raise RuntimeError('aggregate inputs changed')
    for path in list(OBSERVED): sha(path)
    report = {'schema':'fdec294-aggregate/v1', 'scope':'24 newly invented cases; labels are author intentions, not independent truth',
              'limitations':'No real-mail accuracy or safety claim. Route fallback is not visible. Native decode counts are calls, not successful completions. Unit memory includes verification and filesystem cache. One observation per profile.',
              'default_control':control, 'profiles':profiles, 'full_profile_compared_to_merged_q8':comparison}
    out = ROOT/'aggregate-v1.json'
    fd = os.open(out, os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd,'w',encoding='ascii') as file:
        json.dump(report,file,sort_keys=True,separators=(',',':')); file.flush(); os.fsync(file.fileno())
    print('Private grouped aggregate written.')

if __name__ == '__main__': main()
