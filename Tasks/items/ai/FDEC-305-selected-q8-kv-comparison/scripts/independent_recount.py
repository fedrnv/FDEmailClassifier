#!/usr/bin/env python3
"""Independent, private recount of the completed FDEC-305 v2 evidence.

Run only in the dedicated isolated root-owned unit after all stages complete.
It prints PASS or FAIL only; it never emits individual records or identities.
"""
import errno
import hashlib
import json
import math
import os
from pathlib import Path
import re
import socket
import stat
import statistics
import sys
import types
from collections import Counter

ROOT = Path('/root/fdec305-selected-q8kv-20261206-v2')
UNIT = 'fdec305-v2-independent-recount'
CODE_SHA = '92832b23acd87f629d03523c765e65cbdd88464f5a86cf27763cfd2dd82ceb70'
MODES = ('technical-baseline', 'technical', 'deny', 'baseline-short', 'q8-short', 'baseline-long', 'q8-long')
STAGES = ('prepare', 'build') + MODES + ('aggregate',)
FIELDS = ('LoadState', 'ActiveState', 'SubState', 'Result', 'ExecMainCode', 'ExecMainStatus')
HEADS = ('spam', 'phishing', 'malware')
OBSERVED = {}


def require(value):
    if not value:
        raise ValueError('independent evidence check failed')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path, private=True, links=1):
    path = Path(path)
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_uid == 0 and info.st_nlink == links)
    require(not (stat.S_IMODE(info.st_mode) & (0o077 if private else 0o022)))
    require(path.resolve(strict=True) == path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as f:
        opened = os.fstat(f.fileno())
        require((opened.st_dev, opened.st_ino, opened.st_size, opened.st_nlink) ==
                (info.st_dev, info.st_ino, info.st_size, info.st_nlink))
        data = f.read()
        after = os.fstat(f.fileno())
        require((after.st_dev, after.st_ino, after.st_size, after.st_nlink) ==
                (opened.st_dev, opened.st_ino, opened.st_size, opened.st_nlink))
    current = digest(data)
    if path in OBSERVED:
        require(OBSERVED[path] == (current, private, links))
    OBSERVED[path] = (current, private, links)
    return data


def object_at(path):
    return json.loads(read(path))


def isolation():
    require(os.geteuid() == 0 and sys.version_info[:2] == (3, 13))
    path = Path('/proc/self/cgroup').read_text().strip()
    require(path == '0::/system.slice/' + UNIT + '.service')
    group = Path('/sys/fs/cgroup') / path[4:]
    require(int((group/'memory.max').read_text()) == 9 * 1024**3)
    require(int((group/'memory.swap.max').read_text()) == 0)
    quota, period = map(int, (group/'cpu.max').read_text().split())
    require(0 < quota <= 2 * period and int((group/'pids.max').read_text()) <= 128)
    require(os.stat('/proc/self/ns/net').st_ino != os.stat('/proc/1/ns/net').st_ino)
    for family in (socket.AF_INET, socket.AF_INET6, socket.AF_UNIX, socket.AF_NETLINK, socket.AF_PACKET):
        for kind in (socket.SOCK_STREAM, socket.SOCK_DGRAM):
            try:
                sock = socket.socket(family, kind)
            except OSError as exc:
                require(exc.errno in (errno.EPERM, errno.EACCES, errno.EAFNOSUPPORT))
            else:
                sock.close()
                raise ValueError('socket allowed')
    for fd in Path('/proc/self/fd').iterdir():
        try:
            require(not stat.S_ISSOCK(fd.stat().st_mode))
        except FileNotFoundError:
            pass
    return group


def quiet_stages():
    for stage in STAGES:
        require(not os.path.lexists(ROOT / (stage + '-start-uncertain.json')))
        events = Path('/sys/fs/cgroup/system.slice') / ('fdec305-v2-' + stage + '.service') / 'cgroup.events'
        if events.exists():
            require(dict(x.split() for x in events.read_text().splitlines()).get('populated') == '0')


def traces(log, indices):
    pieces = re.split(r'FDEC305 request index=(\d+)\s*', log)
    require([int(pieces[i]) for i in range(1, len(pieces), 2)] == indices)
    result = {}
    for i in range(1, len(pieces), 2):
        index, part = int(pieces[i]), pieces[i + 1]
        require(re.findall(r'FDEC305 phase=(\w+)', part) == ['first_begin', 'first_end'])
        require('FDEC305 phase=first_begin context=2048' in part)
        require(re.search(r'FDEC305 phase=first_end context=2048 context_error=(true|false)', part))
        roles = {}
        for line in part.splitlines():
            match = re.fullmatch(r'FDEC305 role=([01]) kind=general outcome=(\w+) status=(\w+) attempts=(\d+)', line)
            sec = re.fullmatch(r'FDEC305 role=2 kind=security outcome=(\w+)', line)
            if match:
                role = int(match[1]); require(role not in roles)
                roles[role] = (match[2], match[3], match[4])
            elif sec:
                require(2 not in roles); roles[2] = (sec[1], 'none', 'none')
            elif 'FDEC305 role=' in line:
                raise ValueError('bad role marker')
        result[index] = (part, roles)
    return result


def main():
    group = isolation()
    for directory in (Path('/root'), ROOT):
        st = directory.lstat()
        require(stat.S_ISDIR(st.st_mode) and st.st_uid == 0 and not stat.S_IMODE(st.st_mode) & 0o077)
        require(directory.resolve(strict=True) == directory)
    quiet_stages()
    code = read(ROOT/'code-sha256.json')
    require(digest(code) == CODE_SHA)
    manifest = json.loads(code)
    require(set(manifest) == {'prepare.py', 'run.py', 'overlay.py', 'probe.rs', 'aggregate.py'})
    for name, wanted in manifest.items():
        require(digest(read(ROOT/name)) == wanted)

    # The published provenance verifier is used only for lineage and retained
    # snapshots, never to compute output counts or paired comparisons.
    os.environ['FDEC305_CODE_SHA'] = CODE_SHA
    module = types.ModuleType('fdec305_provenance')
    module.__file__ = str(ROOT/'prepare.py')
    exec(compile(read(ROOT/'prepare.py'), module.__file__, 'exec'), module.__dict__)
    inputs = module.verify()

    for stage in STAGES:
        proof = object_at(ROOT/(stage+'-terminal.json'))
        artifact = ROOT/('preparation.json' if stage == 'prepare' else 'build.json' if stage == 'build'
                         else 'aggregate.json' if stage == 'aggregate' else stage+'-case.json')
        require(proof.get('phase') == 'complete' and proof.get('stage') == stage)
        require(proof.get('unit') == 'fdec305-v2-'+stage and proof.get('code_sha256') == CODE_SHA)
        require(tuple(proof.get('state', {}).get(k) for k in FIELDS) == ('loaded','active','exited','success','1','0'))
        require(proof.get('artifact_sha256') == digest(read(artifact)))

    build = object_at(ROOT/'build.json')
    require(build.get('phase') == 'complete' and build.get('inputs') == inputs)
    for name in ('default', 'baseline', 'q8'):
        b = build['builds'][name]
        require(digest(read(b['binary'])) == b['sha256'])
        require(digest(read(ROOT/(name+'-build.log'))) == b['log_sha256'])
    normal = build['normal']
    require(digest(read(normal['path'], private=False, links=2)) == normal['sha256'])
    require(digest(read(ROOT/'normal-build.log')) == build['normal_log_sha256'])

    parser = ROOT/'strict-parser'/'fdemailclassifier'
    require(digest(read(parser/'__init__.py')) == '051668acdd1adfc14fe1ea0fa9159d7f914fa9a11bbf8f9f7c42fbe061d94b9a')
    require(digest(read(parser/'_native.so')) == '142f60f9cda494ea162a4999709e5f6e97481bee69a62ed024ccb21e3a7f34a9')
    sys.path.insert(0, str(parser.parent))
    import fdemailclassifier as fdec
    require(Path(fdec.__file__).resolve() == parser/'__init__.py')
    require(Path(fdec._native.__file__).resolve() == parser/'_native.so')
    require(not any(x.startswith('_synthetic_') for x in dir(fdec._native)))

    corpus = object_at(ROOT/'corpus.json')['rows']
    aggregate = object_at(ROOT/'aggregate.json')
    require(aggregate.get('schema') == 'fdec305-aggregate/v1' and aggregate.get('phase') == 'complete')
    all_results = {}
    for mode in MODES:
        case = object_at(ROOT/(mode+'-case.json'))
        output = read(ROOT/('case-'+mode)/'results.jsonl')
        log = read(ROOT/(mode+'-case.log')).decode('utf-8')
        bname = 'default' if mode == 'deny' else 'baseline' if mode in ('technical-baseline','baseline-short','baseline-long') else 'q8'
        require(case.get('phase') == 'complete' and case.get('mode') == mode and case.get('inputs') == inputs)
        require(case.get('build_sha256') == digest(read(ROOT/'build.json')))
        require(case.get('binary_sha256') == build['builds'][bname]['sha256'])
        require(case.get('output_sha256') == digest(output) and case.get('log_sha256') == digest(log.encode('utf-8')))
        require(all(case['memory_events'].get(x) == 0 for x in ('max','oom','oom_kill')))
        counts = []
        for m in re.finditer(r'^FDEC305 cache role=(\d+) flags=(-?\d+) ubatch=(\d+)$', log, re.M):
            role, flags, batch = map(int, m.groups())
            wanted = 24 if bname == 'baseline' else 7
            require(flags >= 0 and flags & wanted == wanted and batch == 512)
            counts.append({'role':role,'flags':flags,'ubatch':batch})
        require(sorted(x['role'] for x in counts) == [0,1,2])
        require(counts == case['cache_observations'] == aggregate['cache_observations'][mode])
        rows = [json.loads(line) for line in output.splitlines()]
        indices = list(range(24)) if mode.endswith('-short') else [24] if mode.endswith('-long') else [0]
        require(len(rows) == len(indices)+2 and rows[0]['mode'] == mode and rows[0]['stub'] is False)
        require(rows[0]['mask'] == 7 and rows[0]['threads'] == 2 and rows[0]['context'] == 2048)
        require(rows[-1] == {'kind':'complete','requests':len(indices),'snapshot_released':True})
        require([r['index'] for r in rows[1:-1]] == indices)
        parts = traces(log, indices)
        valid, routes, outcomes, errors = {}, Counter(), Counter(), Counter()
        for row in rows[1:-1]:
            idx = row['index']; text, roles = parts[idx]
            require(row['kind'] == 'request' and row['group'] == corpus[idx]['group'])
            require(type(row['native_decode_calls']) is int and row['native_decode_calls'] >= 0)
            require(type(row['seconds']) in (int,float) and math.isfinite(row['seconds']) and row['seconds'] >= 0)
            require(len(re.findall(r'FDEC305 decode role=[01] kind=general status=', text)) == row['native_decode_calls'])
            for role in (0,1,2):
                value = roles.get(role, ('omitted','none','none'))
                outcomes[str(role)+':'+':'.join(value)] += 1
            usable = [roles.get(role, ('','',''))[:2] == ('UncalibratedModel','Classified') for role in (0,1)]
            routes['both' if all(usable) else 'first_only' if usable[0] else 'second_only' if usable[1] else 'no_usable'] += 1
            if row['outcome'] == 'schema_valid':
                result = row['result']
                require(isinstance(result,dict) and fdec.parse_result(json.dumps(result,separators=(',',':'))) == result)
                require(all(role in roles for role in (0,1,2)) and roles[2][0] == 'ok')
                for role in (0,1,2):
                    guards = re.findall(fr'FDEC305 guard role={role} general={int(role != 2)} tokens=([1-9]\d*) capacity=2048',text)
                    require(len(guards) == (1 if role == 2 else 2))
                    require(roles[role][0] not in ('error','context','verification','classifier','backend'))
                    if role == 2 or roles[role][0] == 'UncalibratedModel':
                        require(re.search(fr'FDEC305 decode role={role} kind={"security" if role == 2 else "general"} status=0\b',text))
                valid[idx] = result
            else:
                require(row['outcome'] == 'error' and isinstance(row.get('error'),str) and 'result' not in row)
                msg = row['error'].lower()
                category = ('timeout' if 'timeout' in msg or 'deadline' in msg else 'submit' if msg.startswith('submit:')
                            else 'wait' if msg.startswith('wait:') else 'composition' if msg == 'composition' else 'other')
                errors[category] += 1
        summary = aggregate['runs'][mode]
        require(summary['valid'] == len(valid) and summary['errors'] == sum(errors.values()) and summary['unrun'] == 0)
        require(summary['error_kinds'] == dict(errors) and summary['routes'] == dict(routes) and summary['role_outcomes'] == dict(outcomes))
        require(summary['median_seconds'] == statistics.median(r['seconds'] for r in rows[1:-1]))
        for key in ('elapsed_seconds','cgroup_peak_bytes','memory_events'):
            require(summary[key] == case[key])
        for key in ('preparation_seconds','startup_seconds'):
            require(summary[key] == rows[0][key])
        require(summary['maximum_request_rss_kib'] == max(r['rss_kib'] for r in rows[1:-1]))
        require(summary['maximum_request_hwm_kib'] == max(r['hwm_kib'] for r in rows[1:-1]))
        require(summary['child_peak_rss_bytes'] == case['metrics']['child_peak_rss_bytes'])
        if mode in ('technical','technical-baseline'):
            security = read(ROOT/(mode+'-security.log'))
            require(digest(security) == case['technical_log_sha256'] and b'1 passed; 0 failed' in security)
            text, roles = parts[0]
            for role in (0,1):
                require(roles.get(role,('',))[0] in ('UncalibratedModel','SafeFallback'))
                require(len(re.findall(fr'FDEC305 guard role={role} general=1 tokens=[1-9]\d* capacity=2048',text)) == 2)
                require(re.search(fr'FDEC305 decode role={role} kind=general status=0\b',text))
        if mode == 'deny':
            text, roles = parts[0]
            require(len(valid) == 0 and roles.get(0) == ('error','backend','0'))
            require('FDEC305 guard role=' not in text and 'FDEC305 decode role=' not in text)
        all_results[mode] = valid

    left, right = all_results['baseline-short'], all_results['q8-short']
    pairs = sorted(set(left) & set(right)); comp = aggregate['short_comparison']
    require(comp['paired'] == len(pairs) and comp['unpaired'] == 24-len(pairs))
    require(comp['full_equal'] == sum(left[i] == right[i] for i in pairs))
    require(comp['topics_equal'] == sum(set(left[i]['topics']) == set(right[i]['topics']) for i in pairs))
    for field in ('status','priority','suggested_action'):
        require(comp[field+'_equal'] == sum(left[i][field] == right[i][field] for i in pairs))
    for head in HEADS:
        require(comp['security_equal'][head] == sum(left[i]['security'][head] == right[i]['security'][head] for i in pairs))
        for a in ('clear','flagged','unknown'):
            for b in ('clear','flagged','unknown'):
                require(comp['security_transitions'][head][a+' -> '+b] ==
                        sum(left[i]['security'][head] == a and right[i]['security'][head] == b for i in pairs))
    left, right = all_results['baseline-long'], all_results['q8-long']
    paired = 24 in left and 24 in right
    lc = aggregate['long_comparison']
    require(lc['paired'] == paired and lc['full_equal'] == (left[24] == right[24] if paired else None))
    if paired:
        fields = {k:left[24][k] == right[24][k] for k in ('status','topics','priority','suggested_action')}
        fields['security'] = {h:left[24]['security'][h] == right[24]['security'][h] for h in HEADS}
        require(lc['field_equal'] == fields)
    else:
        require(lc['field_equal'] is None)
    require(module.verify() == inputs)
    quiet_stages()
    for path, (_, private, links) in list(OBSERVED.items()):
        read(path, private=private, links=links)
    events = dict(line.split() for line in (group/'memory.events').read_text().splitlines())
    require(all(int(events.get(k, '-1')) == 0 for k in ('max','oom','oom_kill')))


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        print('FAIL')
        raise SystemExit(1)
    print('PASS')
