#!/usr/bin/env python3
"""Independently recount the private FDEC-294 records; print only PASS/FAIL.

Run only after every case and the initial aggregate have finished. This script
does not launch inference, import the measured runtime, or publish records.
It checks the v1 wire contract independently using its published Rust rules.
"""
import hashlib
import json
import math
import os
import stat
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path('/root/fdec294-q8-worker-20261206')
OLD = Path('/root/fdec280-full-v4-20261205')
GROUPS = ('ordinary', 'spam', 'phishing')
HEADS = ('spam', 'phishing', 'malware')
DECISIONS = ('flagged', 'clear', 'unknown')
TOPICS = frozenset(('work', 'personal', 'finance', 'shopping', 'travel', 'social',
                    'newsletters', 'marketing', 'education', 'health', 'legal', 'other'))
SEEN = {}


def fail():
    raise ValueError('recount failed')


def protected(path, directory=False):
    info = path.lstat()
    if (not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode))
            or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077
            or path.resolve(strict=True) != path or (not directory and info.st_nlink != 1)):
        fail()
    return info


def read(path):
    before = protected(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        info = os.fstat(file.fileno())
        if (info.st_dev, info.st_ino) != (before.st_dev, before.st_ino):
            fail()
        data = file.read()
    digest = hashlib.sha256(data).hexdigest()
    if path in SEEN and SEEN[path] != digest:
        fail()
    SEEN[path] = digest
    return data


def load(path):
    return json.loads(read(path))


def number(value, *, positive=False):
    return (type(value) in (int, float) and math.isfinite(value)
            and (value > 0 if positive else value >= 0))


def classification(value):
    if not isinstance(value, dict) or set(value) != {
        'schema_version', 'status', 'topics', 'priority', 'security', 'suggested_action'
    }:
        fail()
    topics = value['topics']
    if (value['schema_version'] != '1' or value['status'] not in ('classified', 'unknown', 'abstained')
            or type(topics) is not list or len(topics) > 12
            or any(type(topic) is not str or topic not in TOPICS for topic in topics)
            or len(set(topics)) != len(topics)
            or value['priority'] not in ('unknown', 'low', 'normal', 'high', 'urgent')
            or value['suggested_action'] not in ('none', 'review', 'reply', 'archive')):
        fail()
    security = value['security']
    if (not isinstance(security, dict) or set(security) != set(HEADS)
            or any(security[h] not in DECISIONS for h in HEADS)):
        fail()
    if value['status'] == 'classified' and not topics:
        fail()
    if value['status'] != 'classified' and (topics or value['priority'] != 'unknown'
                                              or value['suggested_action'] != 'review'):
        fail()
    return value


def empty_cgroup(mode):
    name = 'fdec294-case-' + mode + '.service'
    if os.path.lexists(ROOT / (mode + '-start-uncertain.json')):
        fail()
    path = Path('/sys/fs/cgroup/system.slice') / name
    if path.exists():
        fields = dict(line.split() for line in (path / 'cgroup.events').read_text().splitlines())
        if fields.get('populated') != '0':
            fail()


def main():
    if os.geteuid() != 0:
        fail()
    for path in (Path('/root'), ROOT, OLD, OLD / 'cases'):
        protected(path, True)
    aggregate = load(ROOT / 'aggregate-v1.json')
    if aggregate.get('schema') != 'fdec294-aggregate/v1':
        fail()
    corpus = load(ROOT / 'corpus.json')
    rows = corpus['rows']
    if (corpus.get('schema') != 'fdec-artificial-safety-smoke/v1'
            or corpus.get('source') != 'newly_invented' or len(rows) != 24
            or [row['index'] for row in rows] != list(range(24))
            or any(sum(row['group'] == g for row in rows) != 8 for g in GROUPS)):
        fail()
    before = load(OLD / 'verification-before-final.json')
    after = load(OLD / 'verification-after.json')
    if (before.get('phase') != 'complete' or before.get('stage') != 'before'
            or after.get('phase') != 'complete' or after.get('stage') != 'after'
            or before.get('corpus_sha256') != SEEN[ROOT / 'corpus.json']
            or before.get('corpus_sha256') != after.get('corpus_sha256')):
        fail()
    baseline = load(OLD / 'cases/Q8.json')
    if (SEEN[OLD / 'cases/Q8.json'] != after['case_sha256']['Q8']
            or baseline.get('format') != 'Q8' or baseline.get('phase') != 'complete'
            or baseline.get('test_authority') is not True or baseline.get('real_mail') is not False
            or baseline.get('corpus_sha256') != before['corpus_sha256']
            or len(baseline['observations']) != 24):
        fail()
    baseline_results = []
    for index, item in enumerate(baseline['observations']):
        if item.get('index') != index or item.get('group') != rows[index]['group'] or item.get('outcome') != 'schema_valid':
            fail()
        baseline_results.append(classification(item['result']))

    build = load(ROOT / 'build-attestation.json')
    build_sha = SEEN[ROOT / 'build-attestation.json']
    runner_sha = hashlib.sha256(read(ROOT / 'run_case.py')).hexdigest()
    if (build.get('schema') != 'fdec294-build/v1' or build.get('phase') != 'complete'
            or build.get('test_only') is not True or set(build['builds']) != {'default', 'private'}):
        fail()
    for mode, expected_count in (('default', 0), ('private', 3)):
        item = build['builds'][mode]
        binary = Path(item['binary'])
        if (binary.parent != ROOT / ('target-' + mode) / 'release/deps'
                or not binary.name.startswith('fdemailclassifier_core-')
                or item['qualified_identity_count'] != expected_count
                or hashlib.sha256(read(binary)).hexdigest() != item['sha256']
                or hashlib.sha256(read(ROOT / (mode + '-build.log'))).hexdigest() != item['log_sha256']):
            fail()

    full = {}
    for mask in range(8):
        mode = 'default' if mask == 0 else 'profile-' + str(mask)
        empty_cgroup(mode)
        case = load(ROOT / (mode + '-case.json'))
        terminal = load(ROOT / (mode + '-terminal.json'))
        records = [json.loads(line) for line in read(ROOT / (mode + '.jsonl')).splitlines()]
        if (case.get('schema') != 'fdec294-case/v1' or case.get('phase') != 'complete'
                or case.get('mode') != mode or case.get('mask') != mask
                or case.get('test_only') is not True or case.get('real_mail') is not False
                or case.get('inputs') != build.get('inputs')
                or case.get('build_attestation_sha256') != build_sha
                or case.get('binary_sha256') != build['builds']['default' if mask == 0 else 'private']['sha256']
                or case.get('output_sha256') != SEEN[ROOT / (mode + '.jsonl')]
                or terminal.get('schema') != 'fdec294-terminal/v1' or terminal.get('phase') != 'complete'
                or terminal.get('unit') != 'fdec294-case-' + mode
                or terminal.get('case_sha256') != SEEN[ROOT / (mode + '-case.json')]
                or terminal.get('output_sha256') != SEEN[ROOT / (mode + '.jsonl')]
                or terminal.get('runner_sha256') != runner_sha
                or terminal.get('build_attestation_sha256') != build_sha):
            fail()
        state = terminal['state']
        fields = ('LoadState', 'ActiveState', 'SubState', 'Result', 'ExecMainCode', 'ExecMainStatus')
        if (tuple(state.get(k) for k in fields) != ('loaded', 'active', 'exited', 'success', '1', '0')
                or state.get('ControlGroup') not in ('', '/system.slice/fdec294-case-' + mode + '.service')):
            fail()
        for suffix, key in (('-stdout.log', 'stdout_sha256'), ('-stderr.log', 'stderr_sha256')):
            if hashlib.sha256(read(ROOT / (mode + suffix))).hexdigest() != case.get(key):
                fail()
        expected = 1 if mask == 0 else 24
        if (len(records) != expected + 2 or records[0].get('kind') != 'start'
                or records[-1] != {'kind': 'complete', 'requests': expected, 'snapshot_released': True}):
            fail()
        start = records[0]
        if (start.get('mode') != mode or start.get('mask') != (7 if mask == 0 else mask)
                or start.get('context') != 2048 or start.get('threads') != 2
                or start.get('test_authority') is not True or start.get('stub') is not False
                or not number(start.get('preparation_seconds')) or not number(start.get('startup_seconds'))
                or type(start.get('snapshot_bytes')) is not int or start['snapshot_bytes'] <= 0):
            fail()
        for field in ('process_peak_rss_bytes', 'cgroup_peak_bytes'):
            if type(case.get(field)) is not int or case[field] <= 0:
                fail()
        if not number(case.get('elapsed_seconds'), positive=True):
            fail()
        events = case['memory_events']
        if any(type(events.get(k)) is not int or events[k] != 0 for k in ('oom', 'oom_kill', 'max')):
            fail()
        valid = {}
        calls = Counter()
        statuses = Counter()
        times = []
        valid_times = []
        errors = 0
        for index, item in enumerate(records[1:-1]):
            seconds, decode = item.get('seconds'), item.get('native_decode_calls')
            if (item.get('kind') != 'request' or item.get('index') != index
                    or item.get('group') != rows[index]['group'] or not number(seconds)
                    or seconds > 3600 or type(decode) is not int or decode not in (0, 1, 2)):
                fail()
            times.append(seconds)
            calls[decode] += 1
            if item.get('outcome') == 'schema_valid':
                value = classification(item['result'])
                valid[index] = value
                valid_times.append(seconds)
                statuses[value['status']] += 1
            elif item.get('outcome') == 'error' and type(item.get('error')) is str and 'result' not in item:
                errors += 1
            else:
                fail()
        if mask == 0 and (errors != 1 or calls[0] != 1 or records[1].get('error') != 'ClassificationFailed'):
            fail()
        group_counts = {}
        for group in GROUPS:
            group_counts[group] = {}
            for head in HEADS:
                group_counts[group][head] = {d: sum(value['security'][head] == d
                    for index, value in valid.items() if rows[index]['group'] == group) for d in DECISIONS}
        expected_summary = {
            'schema_valid': len(valid), 'errors': errors, 'unrun': expected - len(valid) - errors,
            'native_decode_calls_per_request': {str(i): calls[i] for i in (0, 1, 2)},
            'status_counts': dict(statuses), 'decisions_by_intended_group': group_counts,
            'median_all_attempts_seconds': round(statistics.median(times), 3) if times else None,
            'median_schema_valid_seconds': round(statistics.median(valid_times), 3) if valid_times else None,
            'preparation_seconds': start['preparation_seconds'], 'startup_seconds': start['startup_seconds'],
            'snapshot_bytes': start['snapshot_bytes'], 'elapsed_seconds': case['elapsed_seconds'],
            'process_peak_rss_bytes': case['process_peak_rss_bytes'],
            'unit_cgroup_peak_bytes': case['cgroup_peak_bytes'], 'memory_events': events,
        }
        actual = aggregate['default_control'] if mask == 0 else aggregate['profiles'][str(mask)]
        if actual != expected_summary:
            fail()
        if mask == 7:
            full = valid
        empty_cgroup(mode)

    indexes = sorted(full)
    pairs = [(baseline_results[i], full[i]) for i in indexes]
    comparison = {'paired_schema_valid': len(pairs), 'whole_result_equal': sum(a == b for a, b in pairs),
                  'topic_set_equal': sum(set(a['topics']) == set(b['topics']) for a, b in pairs)}
    for field in ('status', 'priority', 'suggested_action'):
        comparison[field + '_equal'] = sum(a[field] == b[field] for a, b in pairs)
    comparison['security_transitions'] = {}
    for head in HEADS:
        transitions = Counter((a['security'][head], b['security'][head]) for a, b in pairs)
        comparison['security_transitions'][head] = {a + ' -> ' + b: transitions[a, b]
            for a in DECISIONS for b in DECISIONS}
    if comparison != aggregate['full_profile_compared_to_merged_q8']:
        fail()
    for path, digest in list(SEEN.items()):
        if hashlib.sha256(read(path)).hexdigest() != digest:
            fail()
    for mask in range(8):
        empty_cgroup('default' if mask == 0 else 'profile-' + str(mask))


if __name__ == '__main__':
    try:
        main()
    except Exception:
        print('FAIL')
        sys.exit(1)
    print('PASS')
