#!/usr/bin/env python3
"""Independently recount completed FDEC-297 cases; never load model weights.

Run only after both cases, the first aggregate and all terminal proofs finish.
Keep the resulting report private: its long-input observations describe one
invented example. Standard output contains only PASS or FAIL.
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

ROOT = Path('/root/fdec297-microbatch-shared-20261206-v2')
OLD = Path('/root/fdec294-q8-worker-20261206')
SELECTED = Path('/root/fdec291-private-q8-guard-20261206')
MANIFEST_SHA = '43b0e741c6ac0334681b45ee188cc6aad219bdc8aae288ecbeffd90faad092bb'
MODES = ('prepare', 'build', 'default', 'baseline', 'small')
HEADS = ('spam', 'phishing', 'malware')
STATES = ('clear', 'flagged', 'unknown')
GROUPS = ('ordinary', 'spam', 'phishing')
TOPICS = frozenset(('work', 'personal', 'finance', 'shopping', 'travel', 'social',
                    'newsletters', 'marketing', 'education', 'health', 'legal', 'other'))
OBSERVED = {}


def require_isolation():
    unit = 'fdec297v2-independent-recount'
    line = Path('/proc/self/cgroup').read_text(encoding='ascii').strip()
    if line != '0::/system.slice/' + unit + '.service':
        fail()
    group = Path('/sys/fs/cgroup') / line[4:]
    if (int((group / 'memory.max').read_text()) != 9663676416
            or int((group / 'memory.swap.max').read_text()) != 0):
        fail()
    quota, period = map(int, (group / 'cpu.max').read_text().split())
    if quota <= 0 or period <= 0 or quota > 2 * period or not 0 < int((group / 'pids.max').read_text()) <= 128:
        fail()
    if os.stat('/proc/self/ns/net').st_ino == os.stat('/proc/1/ns/net').st_ino:
        fail()
    for family in (socket.AF_INET, socket.AF_INET6, socket.AF_UNIX, socket.AF_NETLINK, socket.AF_PACKET):
        for kind in (socket.SOCK_STREAM, socket.SOCK_DGRAM):
            try:
                trial = socket.socket(family, kind)
            except OSError as exc:
                if exc.errno in (errno.EPERM, errno.EACCES, errno.EAFNOSUPPORT):
                    continue
                raise
            trial.close()
            fail()
    for descriptor in Path('/proc/self/fd').iterdir():
        try:
            if stat.S_ISSOCK(descriptor.stat().st_mode):
                fail()
        except FileNotFoundError:
            pass
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    return group


def fail():
    raise ValueError('independent recount failed')


def private(path, directory=False):
    info = path.lstat()
    if (not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode))
            or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077
            or path.resolve(strict=True) != path or (not directory and info.st_nlink != 1)):
        fail()
    return info


def read(path):
    before = private(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        current = os.fstat(file.fileno())
        if (current.st_dev, current.st_ino) != (before.st_dev, before.st_ino):
            fail()
        data = file.read()
    digest = hashlib.sha256(data).hexdigest()
    if path in OBSERVED and OBSERVED[path] != digest:
        fail()
    OBSERVED[path] = digest
    return data


def unique_pairs(items):
    value = {}
    for key, item in items:
        if key in value:
            fail()
        value[key] = item
    return value


def parse(data):
    return json.loads(data, object_pairs_hook=unique_pairs,
                      parse_constant=lambda _: fail())


def load(path):
    return parse(read(path))


def digest(path):
    return hashlib.sha256(read(path)).hexdigest()


def quiet():
    for mode in MODES:
        if os.path.lexists(ROOT / (mode + '-start-uncertain.json')):
            fail()
        group = Path('/sys/fs/cgroup/system.slice') / ('fdec297v2-' + mode + '.service')
        if group.exists():
            values = dict(line.split() for line in (group / 'cgroup.events').read_text().splitlines())
            if values.get('populated') != '0':
                fail()


def finite(value, positive=False):
    return (type(value) in (float, int) and math.isfinite(value)
            and (0 < value <= 3600 if positive else 0 <= value <= 3600))


def classification(value):
    if type(value) is not dict or set(value) != {
        'schema_version', 'status', 'topics', 'priority', 'security', 'suggested_action'
    }:
        fail()
    topics, security = value['topics'], value['security']
    if (value['schema_version'] != '1' or value['status'] not in ('classified', 'unknown', 'abstained')
            or type(topics) is not list or len(topics) > 12
            or any(type(t) is not str or t not in TOPICS for t in topics) or len(set(topics)) != len(topics)
            or value['priority'] not in ('unknown', 'low', 'normal', 'high', 'urgent')
            or value['suggested_action'] not in ('none', 'review', 'reply', 'archive')
            or type(security) is not dict or set(security) != set(HEADS)
            or any(security[h] not in STATES for h in HEADS)):
        fail()
    if value['status'] == 'classified' and not topics:
        fail()
    if value['status'] != 'classified' and (topics or value['priority'] != 'unknown'
                                             or value['suggested_action'] != 'review'):
        fail()
    return value


def native_events(raw, count):
    """Use a separate state machine for the test-only stderr diagnostics."""
    groups = [[] for _ in range(count)]
    next_marker = 0
    current = None
    event_re = re.compile(r'FDEC297 (tokenize|generation|security|generation_decode|security_decode) (.*)$')
    fields = {'tokenize': {'role', 'tokens', 'capacity'},
              'generation': {'role', 'status', 'tokens', 'context', 'max', 'ubatch', 'causal'},
              'security': {'role', 'tokens', 'context', 'ubatch', 'causal'},
              'generation_decode': {'role', 'status'}, 'security_decode': {'role', 'status'}}
    for line in raw.decode('utf-8', 'strict').splitlines():
        marker = re.search(r'FDEC297 request index=(\d+)', line)
        if marker:
            index = int(marker.group(1))
            if index != next_marker or index >= count:
                fail()
            current, next_marker = index, index + 1
            continue
        match = event_re.search(line)
        if not match:
            continue
        if current is None:
            fail()
        kind = match.group(1)
        values = {}
        for token in match.group(2).split():
            key, sep, value = token.partition('=')
            if not sep or key in values or re.fullmatch(r'-?\d+', value) is None:
                fail()
            values[key] = int(value)
        if (set(values) != fields[kind] or values['role'] not in (0, 1, 2)
                or kind.startswith('generation') and values['role'] not in (0, 1)
                or kind.startswith('security') and values['role'] != 2):
            fail()
        groups[current].append((kind, values))
    if next_marker != count:
        fail()
    for group in groups:
        started, ended = set(), set()
        for kind, values in group:
            role = values['role']
            if kind in ('generation', 'security'):
                key = (kind, role)
                if key in started:
                    fail()
                started.add(key)
            if kind.endswith('_decode'):
                key = (kind.removesuffix('_decode'), role)
                if key not in started or key in ended:
                    fail()
                ended.add(key)
    return groups


def stage_proofs(code_sha):
    for mode in MODES:
        proof = load(ROOT / (mode + '-terminal.json'))
        path = ROOT / ('preparation.json' if mode == 'prepare' else
                       'build-attestation.json' if mode == 'build' else mode + '-case.json')
        artifact = read(path)
        state = proof.get('state', {})
        fields = ('LoadState', 'ActiveState', 'SubState', 'Result', 'ExecMainCode', 'ExecMainStatus')
        if (proof.get('schema') != 'fdec297-terminal/v1' or proof.get('phase') != 'complete'
                or proof.get('mode') != mode or proof.get('unit') != 'fdec297v2-' + mode
                or proof.get('code_sha256') != code_sha
                or proof.get('artifact_sha256') != hashlib.sha256(artifact).hexdigest()
                or tuple(state.get(k) for k in fields) != ('loaded', 'active', 'exited', 'success', '1', '0')
                or state.get('ControlGroup') not in ('', '/system.slice/fdec297v2-' + mode + '.service')):
            fail()


def builds(before):
    build = load(ROOT / 'build-attestation.json')
    if (build.get('schema') != 'fdec297-build/v1' or build.get('phase') != 'complete'
            or build.get('test_only') is not True or build.get('inputs') != before
            or set(build.get('builds', {})) != {'default', 'baseline', 'small'}):
        fail()
    for mode in ('default', 'baseline', 'small'):
        item = build['builds'][mode]
        binary = Path(item['binary'])
        if (binary.parent != ROOT / ('target-' + mode) / 'release/deps'
                or not binary.name.startswith('fdemailclassifier_core-')
                or item.get('qualified_identity_count') != (0 if mode == 'default' else 3)
                or digest(binary) != item['sha256'] or digest(ROOT / (mode + '-build.log')) != item['log_sha256']):
            fail()
        config = item['configuration']
        cache, flags = Path(config['cache']), Path(config['flags'])
        parent = ROOT / ('target-' + mode) / 'release/build'
        if (not cache.is_relative_to(parent) or not flags.is_relative_to(parent)
                or digest(cache) != config['cache_sha256'] or digest(flags) != config['flags_sha256']):
            fail()
        text, compiler = read(cache).decode('utf-8'), read(flags).decode('utf-8')
        for key, value in (('FDEC_AVX2', 'ON'), ('FDEC_SHARED_LORA', 'ON'),
                           ('FDEC_SHARED_TEST_COUNTERS', 'ON'),
                           ('FDEC_SMALL_CPU_UBATCH', 'ON' if mode == 'small' else 'OFF')):
            if text.count(key + ':BOOL=' + value + '\n') != 1:
                fail()
        if (text.count('FDEC_VULKAN:UNINITIALIZED=OFF\n') != 1
                or any(text.count(key + ':BOOL=OFF\n') != 1 for key in ('GGML_CUDA','GGML_METAL','GGML_VULKAN'))
                or ('-DFDEC_SMALL_CPU_UBATCH=1' in compiler) != (mode == 'small')):
            fail()
    if digest(ROOT / 'technical-test.log') != build['technical_log_sha256']:
        fail()
    return build


def case(mode, before, build, corpus):
    record = load(ROOT / (mode + '-case.json'))
    path = ROOT / ('case-' + mode) / ('default.jsonl' if mode == 'default' else 'profile-7.jsonl')
    output = read(path)
    log = read(ROOT / (mode + '-case.log'))
    if (record.get('schema') != 'fdec297-case/v1' or record.get('phase') != 'complete'
            or record.get('mode') != mode or record.get('inputs') != before
            or record.get('build_sha256') != OBSERVED[ROOT / 'build-attestation.json']
            or record.get('binary_sha256') != build['builds'][mode]['sha256']
            or record.get('output_sha256') != hashlib.sha256(output).hexdigest()
            or record.get('log_sha256') != hashlib.sha256(log).hexdigest()):
        fail()
    rows = [parse(line) for line in output.splitlines()]
    count = 1 if mode == 'default' else 25
    if (len(rows) != count + 2 or rows[0].get('kind') != 'start'
            or rows[-1] != {'kind':'complete', 'requests':count, 'snapshot_released':True}):
        fail()
    start = rows[0]
    if (start.get('mode') != ('default' if mode == 'default' else 'profile-7')
            or start.get('mask') != 7 or start.get('context') != 2048 or start.get('threads') != 2
            or start.get('test_authority') is not True or start.get('stub') is not False
            or not finite(start.get('preparation_seconds')) or not finite(start.get('startup_seconds'))
            or type(start.get('snapshot_bytes')) is not int or start['snapshot_bytes'] <= 0):
        fail()
    for key in ('process_peak_rss_bytes', 'cgroup_peak_bytes'):
        if type(record.get(key)) is not int or record[key] <= 0:
            fail()
    if not finite(record.get('elapsed_seconds'), True):
        fail()
    memory = record.get('memory_events', {})
    if any(type(memory.get(k)) is not int or memory[k] != 0 for k in ('oom', 'oom_kill', 'max')):
        fail()
    diagnostics = native_events(log, count)
    valid, errors, calls, times = {}, 0, Counter(), []
    for index, row in enumerate(rows[1:-1]):
        decode, seconds = row.get('native_decode_calls'), row.get('seconds')
        if (row.get('kind') != 'request' or row.get('index') != index or row.get('group') != corpus[index]['group']
                or type(decode) is not int or decode not in (0, 1, 2) or not finite(seconds)
                or sum(label == 'generation_decode' for label, _ in diagnostics[index]) != decode):
            fail()
        calls[decode] += 1
        times.append(seconds)
        if row.get('outcome') == 'schema_valid':
            valid[index] = classification(row.get('result'))
        elif row.get('outcome') == 'error' and type(row.get('error')) is str and 'result' not in row:
            errors += 1
        else:
            fail()
    if mode == 'default' and (errors != 1 or rows[1].get('error') != 'ClassificationFailed' or calls[0] != 1):
        fail()
    short_count = min(count, 24)
    short_valid = sum(i < 24 for i in valid)
    short_errors = sum(r['outcome'] == 'error' for r in rows[1:short_count + 1])
    decisions = {g: {h: {s: sum(value['security'][h] == s for i, value in valid.items()
                                   if i < 24 and corpus[i]['group'] == g) for s in STATES}
                     for h in HEADS} for g in GROUPS}
    summary = {'valid':len(valid), 'errors':errors, 'unrun':count-len(valid)-errors,
               'short_valid':short_valid, 'short_errors':short_errors,
               'short_unrun':short_count-short_valid-short_errors,
               'short_status_counts':dict(Counter(valid[i]['status'] for i in valid if i < 24)),
               'short_security_by_intended_group':decisions,
               'long_outcome':rows[25].get('outcome') if count == 25 else None,
               'long_status_private':valid[24]['status'] if 24 in valid else None,
               'decode_calls':{str(n):calls[n] for n in (0, 1, 2)},
               'median_short_seconds':round(statistics.median(times[:24]), 3),
               'long_seconds':round(times[24], 3) if count == 25 else None,
               'preparation_seconds':start['preparation_seconds'], 'startup_seconds':start['startup_seconds'],
               'snapshot_bytes':start['snapshot_bytes'], 'process_peak_rss_bytes':record['process_peak_rss_bytes'],
               'cgroup_peak_bytes':record['cgroup_peak_bytes'], 'memory_events':memory}
    return summary, valid, diagnostics


def role_summary(events):
    result = {}
    for role, kind in ((0, 'generation'), (1, 'generation'), (2, 'security')):
        starts = [v for k, v in events if k == kind and v['role'] == role]
        ends = [v for k, v in events if k == kind + '_decode' and v['role'] == role]
        if len(starts) > 1 or len(ends) > 1:
            fail()
        start = starts[0] if starts else {}
        tokenize = [v for k, v in events if k == 'tokenize' and v['role'] == role]
        status = ends[0]['status'] if ends else None
        if not starts:
            outcome = 'not_reached'
        elif kind == 'generation' and start['status'] != 0:
            outcome = 'tokenization_error'
        elif kind == 'security' and start['tokens'] < 0:
            outcome = 'tokenization_limit'
        elif kind == 'generation' and start['tokens'] + start['max'] > start['context']:
            outcome = 'context_limit'
        elif status is None:
            outcome = 'decode_not_reached'
        else:
            outcome = 'decode_succeeded' if status == 0 else 'decode_failed'
        result[str(role)] = {'outcome':outcome, 'start':start, 'tokenize':tokenize,
                             'decode_status':status,
                             'split_eligible':bool(status == 0 and start.get('tokens', 0) > start.get('ubatch', 0))}
    return result


def main():
    os.umask(0o077)
    if os.geteuid() != 0 or sys.argv[1:]:
        fail()
    recount_group = require_isolation()
    private(Path('/root'), True)
    for path in (ROOT, OLD, SELECTED):
        private(path, True)
    quiet()
    manifest_raw = read(ROOT / 'code-sha256.json')
    if hashlib.sha256(manifest_raw).hexdigest() != MANIFEST_SHA:
        fail()
    code = parse(manifest_raw)
    if set(code) != {'controller.py', 'private_prepare.py', 'private_run.py', 'worker_probe.rs'}:
        fail()
    for name in code:
        if digest(ROOT / name) != code[name]:
            fail()
    stage_proofs(MANIFEST_SHA)
    preparation = load(ROOT / 'preparation.json')
    if (preparation.get('schema') != 'fdec297-preparation/v1'
            or preparation.get('phase') != 'complete' or preparation.get('test_only') is not True):
        fail()
    before = preparation['inputs']
    prior = before['prior']
    source = ROOT / 'source'
    private(source, True)
    shim = source / 'crates/core/src/inference/native/shim.cpp'
    previous = prior['prior']
    if (digest(ROOT / 'worker_probe.rs') != before['probe_sha256']
            or digest(shim) != before['shim_sha256']
            or digest(OLD / 'corpus.json') != prior['corpus_sha256']
            or digest(SELECTED / 'preparation.json') != previous['preparation_sha256']
            or digest(SELECTED / 'manifest.bin') != previous['manifest_sha256']
            or digest(SELECTED / 'description.bin') != previous['description_sha256']
            or digest(SELECTED / 'guard-list.txt') != previous['guard_list_sha256']
            or digest(SELECTED / 'guard-list.txt') != prior['guard_sha256']
            or digest(SELECTED / 'overlay-attestation.json') != previous['overlay_sha256']):
        fail()
    corpus_doc = load(ROOT / 'corpus.json')
    corpus = corpus_doc['rows']
    if (corpus_doc.get('schema') != 'fdec-artificial-safety-smoke/v1'
            or corpus_doc.get('source') != 'newly_invented' or len(corpus) != 25
            or [row.get('index') for row in corpus] != list(range(25))
            or any(sum(row.get('group') == g for row in corpus[:24]) != 8 for g in GROUPS)
            or corpus[24].get('group') != 'ordinary' or OBSERVED[ROOT / 'corpus.json'] != before['combined_sha256']):
        fail()
    build = builds(before)
    runs = {mode:case(mode, before, build, corpus) for mode in ('default', 'baseline', 'small')}
    base, small = runs['baseline'], runs['small']
    pairs = sorted(set(base[1]) & set(small[1]))
    short = [i for i in pairs if i < 24]
    transitions = {h:{left + ' -> ' + right:sum(base[1][i]['security'][h] == left and
                    small[1][i]['security'][h] == right for i in short)
                    for left in STATES for right in STATES} for h in HEADS}
    comparison = {'paired':len(pairs), 'full_equal':sum(base[1][i] == small[1][i] for i in pairs),
                  'topics_equal':sum(set(base[1][i]['topics']) == set(small[1][i]['topics']) for i in pairs),
                  'status_equal':sum(base[1][i]['status'] == small[1][i]['status'] for i in pairs),
                  'priority_equal':sum(base[1][i]['priority'] == small[1][i]['priority'] for i in pairs),
                  'suggested_action_equal':sum(base[1][i]['suggested_action'] == small[1][i]['suggested_action'] for i in pairs),
                  'security_equal':{h:sum(base[1][i]['security'][h] == small[1][i]['security'][h] for i in pairs)
                                    for h in HEADS}, 'short_paired':len(short), 'short_security_transitions':transitions,
                  'long_paired':24 in pairs,
                  'long_full_equal':(base[1][24] == small[1][24]) if 24 in pairs else None}
    aggregate = load(ROOT / 'aggregate.json')
    if (aggregate.get('schema') != 'fdec297-aggregate/v1' or aggregate.get('phase') != 'complete'
            or aggregate.get('test_only') is not True or aggregate.get('real_mail') is not False
            or aggregate.get('default_control') != runs['default'][0] or aggregate.get('baseline') != base[0]
            or aggregate.get('small') != small[0] or aggregate.get('comparison') != comparison
            or aggregate.get('native_long') != {mode:role_summary(runs[mode][2][24])
                                                 for mode in ('baseline', 'small')}):
        fail()
    for path, old in list(OBSERVED.items()):
        if digest(path) != old:
            fail()
    quiet()
    events = dict(line.split() for line in (recount_group / 'memory.events').read_text().splitlines())
    if any(events.get(key) != '0' for key in ('oom', 'oom_kill', 'max')):
        fail()
    report = {'schema':'fdec297-independent-recount/v1', 'phase':'complete', 'test_only':True,
              'real_mail':False, 'default_control':runs['default'][0], 'baseline':base[0], 'small':small[0],
              'comparison':comparison, 'native_long':aggregate['native_long'],
              'limitations':['invented inputs; no quality or authorization claim',
                             'unit peaks include verification and filesystem cache',
                             'microbatch split is inferred from successful decode and effective limit']}
    target = ROOT / 'independent-recount-v1.json'
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as file:
        json.dump(report, file, sort_keys=True, separators=(',', ':'))
        file.flush()
        os.fsync(file.fileno())


if __name__ == '__main__':
    try:
        main()
    except Exception:
        print('FAIL')
        sys.exit(1)
    print('PASS')
