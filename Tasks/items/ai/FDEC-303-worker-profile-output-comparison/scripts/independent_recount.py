#!/usr/bin/env python3
"""Independently verify retained FDEC-294 profiles against FDEC-303.

Run only in the named isolated unit. No model is loaded and no file is written.
Unit stdout and stderr must be null; success is the process exit status.
"""
import errno
import hashlib
import json
import math
import os
import socket
import stat
import statistics
import sys
import types
from collections import Counter
from pathlib import Path

OLD = Path('/root/fdec294-q8-worker-20261206')
NEW = Path('/root/fdec303-profile-compare-20261206')
UNIT = 'fdec303-independent-recount'
COMPARE_SHA = '65d6faa7e95fcb74402f8d94d4160131b3a6e1be5db8aecd262cf7d05d23218c'
PREPARE_SHA = '71227502bf7fcaec8501a3e9731f452bc069726125cda969e76af6543b47c0d6'
STATES = ('clear', 'flagged', 'unknown')
HEADS = ('spam', 'phishing', 'malware')
TOPICS = frozenset(('work', 'personal', 'finance', 'shopping', 'travel', 'social',
                    'newsletters', 'marketing', 'education', 'health', 'legal', 'other'))
SEEN = {}


def checked(path):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077
            or info.st_nlink != 1 or path.resolve(strict=True) != path):
        raise ValueError('invalid protected input')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        before = os.fstat(file.fileno())
        if (before.st_dev, before.st_ino, before.st_size, before.st_nlink) != (info.st_dev, info.st_ino, info.st_size, 1):
            raise ValueError('input changed')
        data = file.read()
        after = os.fstat(file.fileno())
        if (after.st_dev, after.st_ino, after.st_size, after.st_nlink) != (before.st_dev, before.st_ino, before.st_size, 1):
            raise ValueError('input changed')
    digest = hashlib.sha256(data).hexdigest()
    if path in SEEN and SEEN[path] != digest:
        raise ValueError('input changed')
    SEEN[path] = digest
    return data


def load(path):
    return json.loads(checked(path))


def isolation():
    if os.geteuid() != 0 or sys.argv[1:]:
        raise ValueError('invalid invocation')
    line = Path('/proc/self/cgroup').read_text().strip()
    if line != '0::/system.slice/' + UNIT + '.service':
        raise ValueError('wrong unit')
    group = Path('/sys/fs/cgroup') / line[4:]
    if (int((group/'memory.max').read_text()) > 9 * 1024**3
            or int((group/'memory.swap.max').read_text()) != 0
            or int((group/'pids.max').read_text()) > 128):
        raise ValueError('limits')
    quota, period = map(int, (group/'cpu.max').read_text().split())
    if quota > 2 * period or os.stat('/proc/self/ns/net').st_ino == os.stat('/proc/1/ns/net').st_ino:
        raise ValueError('isolation')
    for family in (socket.AF_INET, socket.AF_INET6, socket.AF_UNIX, socket.AF_NETLINK, socket.AF_PACKET):
        for kind in (socket.SOCK_STREAM, socket.SOCK_DGRAM):
            try:
                probe = socket.socket(family, kind)
            except OSError as error:
                if error.errno not in (errno.EPERM, errno.EACCES, errno.EAFNOSUPPORT):
                    raise
            else:
                probe.close()
                raise ValueError('socket available')
    for fd in Path('/proc/self/fd').iterdir():
        try:
            if stat.S_ISSOCK(fd.stat().st_mode):
                raise ValueError('inherited socket')
        except FileNotFoundError:
            pass
    for path in (Path('/root'), OLD, NEW):
        info = path.lstat()
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0
                or stat.S_IMODE(info.st_mode) & 0o077 or path.resolve(strict=True) != path):
            raise ValueError('invalid protected directory')
    return group


def classification(value):
    if not isinstance(value, dict) or set(value) != {'schema_version', 'status', 'topics', 'priority', 'security', 'suggested_action'}:
        raise ValueError('schema')
    topics = value['topics']
    security = value['security']
    if (value['schema_version'] != '1' or value['status'] not in ('classified', 'unknown', 'abstained')
            or type(topics) is not list or len(topics) > 12 or any(type(x) is not str or x not in TOPICS for x in topics)
            or len(set(topics)) != len(topics) or value['priority'] not in ('unknown', 'low', 'normal', 'high', 'urgent')
            or value['suggested_action'] not in ('none', 'review', 'reply', 'archive')
            or not isinstance(security, dict) or set(security) != set(HEADS)
            or any(security[h] not in STATES for h in HEADS)):
        raise ValueError('schema')
    if value['status'] == 'classified' and not topics:
        raise ValueError('schema')
    if value['status'] != 'classified' and (topics or value['priority'] != 'unknown' or value['suggested_action'] != 'review'):
        raise ValueError('schema')
    return value


def quiet(unit, intent):
    if os.path.lexists(intent):
        raise ValueError('unresolved start')
    group = Path('/sys/fs/cgroup/system.slice') / (unit + '.service')
    if group.exists() and dict(line.split() for line in (group/'cgroup.events').read_text().splitlines()).get('populated') != '0':
        raise ValueError('running unit')


def main():
    group = isolation()
    compare = checked(NEW/'compare.py')
    if hashlib.sha256(compare).hexdigest() != COMPARE_SHA:
        raise ValueError('comparison identity')
    terminal = load(NEW/'terminal.json')
    aggregate_data = checked(NEW/'aggregate.json')
    aggregate = json.loads(aggregate_data)
    fields = ('LoadState', 'ActiveState', 'SubState', 'Result', 'ExecMainCode', 'ExecMainStatus')
    completed = ('loaded', 'active', 'exited', 'success', '1', '0')
    if (terminal.get('schema') != 'fdec303-terminal/v1' or terminal.get('unit') != 'fdec303-compare'
            or terminal.get('phase') != 'complete' or terminal.get('code_sha256') != COMPARE_SHA
            or terminal.get('aggregate_sha256') != hashlib.sha256(aggregate_data).hexdigest()
            or tuple(terminal.get('state', {}).get(k) for k in fields) != completed
            or aggregate.get('schema') != 'fdec303-profile-comparison/v1' or aggregate.get('phase') != 'complete'):
        raise ValueError('comparison proof')
    quiet('fdec303-compare', NEW/'start-uncertain.json')
    prep_data = checked(OLD/'prepare.py')
    if hashlib.sha256(prep_data).hexdigest() != PREPARE_SHA:
        raise ValueError('verifier identity')
    verifier = types.ModuleType('independent_prepare')
    verifier.__file__ = str(OLD/'prepare.py')
    exec(compile(prep_data, verifier.__file__, 'exec'), verifier.__dict__)
    before = verifier.verify()
    corpus = load(OLD/'corpus.json')
    rows = corpus['rows']
    if (corpus.get('schema') != 'fdec-artificial-safety-smoke/v1' or corpus.get('source') != 'newly_invented'
            or len(rows) != 24 or [r.get('index') for r in rows] != list(range(24))
            or any(sum(r.get('group') == g for r in rows) != 8 for g in ('ordinary', 'spam', 'phishing'))):
        raise ValueError('corpus')
    build_data = checked(OLD/'build-attestation.json')
    build = json.loads(build_data)
    if (build.get('schema') != 'fdec294-build/v1' or build.get('phase') != 'complete'
            or build.get('source_revision') != '94d0506' or build.get('test_only') is not True
            or build.get('inputs') != before or set(build.get('builds', {})) != {'default', 'private'}):
        raise ValueError('build')
    for name in ('default', 'private'):
        item = build['builds'][name]
        binary = Path(item['binary'])
        if (binary.parent != OLD/('target-'+name)/'release/deps' or not binary.name.startswith('fdemailclassifier_core-')
                or hashlib.sha256(checked(binary)).hexdigest() != item['sha256']
                or hashlib.sha256(checked(OLD/(name+'-build.log'))).hexdigest() != item['log_sha256']):
            raise ValueError('binary')
    runner_sha = hashlib.sha256(checked(OLD/'run_case.py')).hexdigest()
    profiles = {}
    for mask in range(1, 8):
        mode = 'profile-'+str(mask)
        quiet('fdec294-case-'+mode, OLD/(mode+'-start-uncertain.json'))
        case_data = checked(OLD/(mode+'-case.json'))
        case = json.loads(case_data)
        output = checked(OLD/(mode+'.jsonl'))
        proof = load(OLD/(mode+'-terminal.json'))
        if (case.get('schema') != 'fdec294-case/v1' or case.get('phase') != 'complete'
                or case.get('mode') != mode or case.get('mask') != mask or case.get('test_only') is not True
                or case.get('real_mail') is not False or case.get('inputs') != before
                or case.get('build_attestation_sha256') != hashlib.sha256(build_data).hexdigest()
                or case.get('binary_sha256') != build['builds']['private']['sha256']
                or case.get('output_sha256') != hashlib.sha256(output).hexdigest()
                or proof.get('schema') != 'fdec294-terminal/v1' or proof.get('phase') != 'complete'
                or proof.get('unit') != 'fdec294-case-'+mode
                or proof.get('case_sha256') != hashlib.sha256(case_data).hexdigest()
                or proof.get('output_sha256') != case['output_sha256'] or proof.get('runner_sha256') != runner_sha
                or proof.get('build_attestation_sha256') != case['build_attestation_sha256']
                or tuple(proof.get('state', {}).get(k) for k in fields) != completed
                or proof['state'].get('ControlGroup') not in ('', '/system.slice/fdec294-case-'+mode+'.service')):
            raise ValueError('profile proof')
        for suffix, key in (('-stdout.log', 'stdout_sha256'), ('-stderr.log', 'stderr_sha256')):
            if hashlib.sha256(checked(OLD/(mode+suffix))).hexdigest() != case.get(key):
                raise ValueError('log')
        if any(case['memory_events'].get(k) != 0 for k in ('oom', 'oom_kill', 'max')):
            raise ValueError('resource')
        obs = [json.loads(line) for line in output.splitlines()]
        start = obs[0]
        if (len(obs) != 26 or start.get('kind') != 'start' or start.get('mode') != mode or start.get('mask') != mask
                or start.get('context') != 2048 or start.get('threads') != 2 or start.get('test_authority') is not True
                or start.get('stub') is not False or obs[-1] != {'kind':'complete','requests':24,'snapshot_released':True}):
            raise ValueError('profile shape')
        values, elapsed = [], []
        for index, row in enumerate(obs[1:-1]):
            seconds = row.get('seconds')
            if (row.get('kind') != 'request' or row.get('index') != index or row.get('group') != rows[index]['group']
                    or row.get('outcome') != 'schema_valid' or type(row.get('native_decode_calls')) is not int
                    or row['native_decode_calls'] != bool(mask & 1)+bool(mask & 2)
                    or type(seconds) not in (int, float) or not math.isfinite(seconds) or seconds < 0):
                raise ValueError('observation')
            value = classification(row.get('result'))
            if value['security']['malware'] != 'unknown' or (not mask & 4 and any(value['security'][k] != 'unknown' for k in ('spam', 'phishing'))):
                raise ValueError('role boundary')
            values.append(value)
            elapsed.append(seconds)
        resources = {'process_peak_rss_bytes':case['process_peak_rss_bytes'], 'unit_cgroup_peak_bytes':case['cgroup_peak_bytes'],
                     'median_schema_valid_seconds':round(statistics.median(elapsed), 3), 'preparation_seconds':start['preparation_seconds'],
                     'startup_seconds':start['startup_seconds'], 'snapshot_bytes':start['snapshot_bytes']}
        if aggregate['resources'][str(mask)] != resources:
            raise ValueError('resource comparison')
        profiles[mask] = values
    full = profiles[7]
    for mask in range(1, 7):
        sample = profiles[mask]
        paired = list(zip(full, sample))
        equal = {'whole':sum(a == b for a,b in paired),
                 'topics_set':sum(set(a['topics']) == set(b['topics']) for a,b in paired),
                 'topics_wire':sum(a['topics'] == b['topics'] for a,b in paired)}
        for field in ('status', 'priority', 'suggested_action'):
            equal[field] = sum(a[field] == b[field] for a,b in paired)
        target = aggregate['pairs'][str(mask)]
        if (target['paired'] != 24 or target['unpaired'] != 0 or target['equal'] != equal
                or target['general_roles'] != int(bool(mask & 1))+int(bool(mask & 2))
                or target['security_role_enabled'] != bool(mask & 4)):
            raise ValueError('paired comparison')
        for head in HEADS:
            transitions = Counter((a['security'][head], b['security'][head]) for a,b in paired)
            right_counts = Counter(b['security'][head] for _,b in paired)
            expected = {'availability':'unsupported' if head == 'malware' else 'enabled' if mask & 4 else 'omitted',
                        'profile_wire_counts':{state:right_counts[state] for state in STATES},
                        'full_to_profile':{a+' -> '+b:transitions[a,b] for a in STATES for b in STATES}}
            if target['security'][head] != expected:
                raise ValueError('transition comparison')
    if verifier.verify() != before:
        raise ValueError('provenance changed')
    for path in list(SEEN):
        checked(path)
    quiet('fdec303-compare', NEW/'start-uncertain.json')
    for mask in range(1, 8):
        mode = 'profile-'+str(mask)
        quiet('fdec294-case-'+mode, OLD/(mode+'-start-uncertain.json'))
    events = dict(line.split() for line in (group/'memory.events').read_text().splitlines())
    if any(int(events.get(k, '-1')) != 0 for k in ('oom', 'oom_kill', 'max')):
        raise ValueError('recount resources')


if __name__ == '__main__':
    main()
