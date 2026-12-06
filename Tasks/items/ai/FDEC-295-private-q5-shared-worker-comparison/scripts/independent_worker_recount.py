#!/usr/bin/env python3
"""Recount completed private Q5 and Q8 workers without disclosing records.

Run only after both Q5 cases and their terminal proofs are complete. No model is
loaded. The output is a root-private aggregate; stdout contains only PASS/FAIL.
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

Q5 = Path('/root/fdec295-q5-worker-20261206')
Q8 = Path('/root/fdec294-q8-worker-20261206')
BASELINE = Path('/root/fdec280-full-v4-20261205')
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


def read(path, content=True):
    before = protected(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    digest = hashlib.sha256()
    parts = []
    with os.fdopen(fd, 'rb') as file:
        info = os.fstat(file.fileno())
        if (info.st_dev, info.st_ino) != (before.st_dev, before.st_ino):
            fail()
        while True:
            chunk = file.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
            if content:
                parts.append(chunk)
    value = digest.hexdigest()
    if path in SEEN and SEEN[path] != value:
        fail()
    SEEN[path] = value
    return b''.join(parts) if content else value


def load(path):
    return json.loads(read(path))


def finite(value, positive=False):
    return (type(value) in (int, float) and math.isfinite(value)
            and (value > 0 if positive else value >= 0))


def classification(value):
    if not isinstance(value, dict) or set(value) != {
        'schema_version', 'status', 'topics', 'priority', 'security', 'suggested_action'
    }:
        fail()
    topics = value['topics']
    security = value['security']
    if (value['schema_version'] != '1' or value['status'] not in ('classified', 'unknown', 'abstained')
            or type(topics) is not list or len(topics) > 12
            or any(type(topic) is not str or topic not in TOPICS for topic in topics)
            or len(set(topics)) != len(topics)
            or value['priority'] not in ('unknown', 'low', 'normal', 'high', 'urgent')
            or value['suggested_action'] not in ('none', 'review', 'reply', 'archive')
            or not isinstance(security, dict) or set(security) != set(HEADS)
            or any(security[h] not in DECISIONS for h in HEADS)):
        fail()
    if value['status'] == 'classified' and not topics:
        fail()
    if value['status'] != 'classified' and (topics or value['priority'] != 'unknown'
                                              or value['suggested_action'] != 'review'):
        fail()
    return value


def terminal(proof, unit):
    state = proof.get('state', {})
    fields = ('LoadState', 'ActiveState', 'SubState', 'Result', 'ExecMainCode', 'ExecMainStatus')
    if (proof.get('phase') != 'complete' or proof.get('unit') != unit
            or tuple(state.get(k) for k in fields) != ('loaded', 'active', 'exited', 'success', '1', '0')
            or state.get('ControlGroup') not in ('', '/system.slice/' + unit + '.service')):
        fail()
    group = Path('/sys/fs/cgroup/system.slice') / (unit + '.service')
    if group.exists():
        events = dict(line.split() for line in (group / 'cgroup.events').read_text().splitlines())
        if events.get('populated') != '0':
            fail()


def build_info(root, name):
    filename = 'worker-build-attestation.json' if name == 'q5' else 'build-attestation.json'
    build = load(root / filename)
    expected_schema = 'fdec295-worker-build/v1' if name == 'q5' else 'fdec294-build/v1'
    if (build.get('schema') != expected_schema or build.get('phase') != 'complete'
            or build.get('test_only') is not True or set(build.get('builds', {})) != {'default', 'private'}):
        fail()
    for mode, count in (('default', 0), ('private', 3)):
        item = build['builds'][mode]
        binary = Path(item['binary'])
        log = root / (mode + '-build.log')
        if (binary.parent != root / ('target-' + mode) / 'release/deps'
                or not binary.name.startswith('fdemailclassifier_core-')
                or item.get('qualified_identity_count') != count
                or read(binary, False) != item.get('sha256') or read(log, False) != item.get('log_sha256')):
            fail()
    if name == 'q5':
        proof = load(root / 'worker-build-terminal.json')
        terminal(proof, 'fdec295-build-worker')
        if (proof.get('schema') != 'fdec295-worker-build-terminal/v1'
                or proof.get('report_sha256') != SEEN[root / filename]
                or proof.get('preparation_terminal_sha256') != build['inputs']['preparation_terminal_sha256']
                or proof.get('builder_sha256') != read(root / 'build_worker.py', False)
                or proof.get('controller_sha256') != read(root / 'launch_worker_build.py', False)):
            fail()
        if os.path.lexists(root / 'worker-build-uncertain.json'):
            fail()
    return build, SEEN[root / filename]


def q5_provenance(build):
    inputs = build['inputs']
    verified = inputs['verified']
    selected = verified['selected']
    preparation = load(Q5 / 'worker-preparation.json')
    prep_terminal = load(Q5 / 'worker-prepare-terminal.json')
    terminal(prep_terminal, 'fdec295-prepare-worker')
    if (preparation.get('schema') != 'fdec295-worker-preparation/v1'
            or preparation.get('phase') != 'complete' or preparation.get('test_only') is not True
            or preparation.get('verified') != verified
            or prep_terminal.get('schema') != 'fdec295-worker-preparation-terminal/v1'
            or prep_terminal.get('report_sha256') != SEEN[Q5 / 'worker-preparation.json']
            or SEEN[Q5 / 'worker-preparation.json'] != inputs['preparation_sha256']
            or SEEN[Q5 / 'worker-prepare-terminal.json'] != inputs['preparation_terminal_sha256']
            or prep_terminal.get('preparer_sha256') != read(Q5 / 'prepare_worker.py', False)
            or prep_terminal.get('controller_sha256') != read(Q5 / 'launch_worker_preparation.py', False)
            or prep_terminal.get('guard_sha256') != verified['guard_sha256']
            or verified['guard_sha256'] != read(Q5 / 'guard-list.txt', False)
            or prep_terminal.get('probe_sha256') != verified['probe_sha256']
            or verified['probe_sha256'] != read(Q5 / 'worker_probe_q5.rs', False)
            or prep_terminal.get('source_archive_sha256') != verified['source_archive_sha256']
            or verified['source_archive_sha256'] != read(Q5 / 'source.tar', False)
            or verified['corpus_sha256'] != SEEN[Q5 / 'corpus.json']
            or selected['corpus_sha256'] != SEEN[Q5 / 'corpus.json']):
        fail()
    for mode in ('conversion', 'inspection'):
        proof_path = Q5 / ('selected-v1-' + mode + '-terminal.json')
        proof = load(proof_path)
        terminal(proof, 'fdec295-' + ('convert' if mode == 'conversion' else 'inspect') + '-selected-v1')
        if (SEEN[proof_path] != selected[mode + '_terminal_sha256']
                or proof.get('candidate_sha256') != selected['candidate_sha256']
                or os.path.lexists(Q5 / ('selected-v1-' + mode + '-uncertain.json'))):
            fail()
    model = Q5 / 'selected-v1-q5.gguf'
    staged = Q5 / 'selected/cache' / (selected['candidate_sha256'] + '.gguf')
    if (protected(model).st_size != selected['candidate_bytes']
            or protected(staged).st_size != selected['candidate_bytes']
            or read(model, False) != selected['candidate_sha256']
            or read(staged, False) != selected['candidate_sha256']):
        fail()
    if os.path.lexists(Q5 / 'worker-prepare-uncertain.json'):
        fail()


def check_case(root, name, mode, corpus, build, build_sha):
    prefix = 'fdec295' if name == 'q5' else 'fdec294'
    mask = 0 if mode == 'default' else 7
    case = load(root / (mode + '-case.json'))
    proof = load(root / (mode + '-terminal.json'))
    raw = read(root / (mode + '.jsonl'))
    records = [json.loads(line) for line in raw.splitlines()]
    case_schema = 'fdec295-worker-case/v1' if name == 'q5' else 'fdec294-case/v1'
    proof_schema = 'fdec295-worker-terminal/v1' if name == 'q5' else 'fdec294-terminal/v1'
    build_field = 'build_sha256' if name == 'q5' else 'build_attestation_sha256'
    runner_file = 'run_worker_case.py' if name == 'q5' else 'run_case.py'
    if (case.get('schema') != case_schema or case.get('phase') != 'complete'
            or case.get('mode') != mode or case.get('mask') != mask
            or case.get('test_only') is not True or case.get('real_mail') is not False
            or case.get('inputs') != build.get('inputs') or case.get(build_field) != build_sha
            or case.get('binary_sha256') != build['builds']['default' if mask == 0 else 'private']['sha256']
            or case.get('output_sha256') != SEEN[root / (mode + '.jsonl')]
            or proof.get('schema') != proof_schema or proof.get('case_sha256') != SEEN[root / (mode + '-case.json')]
            or proof.get('output_sha256') != SEEN[root / (mode + '.jsonl')]
            or proof.get('runner_sha256') != read(root / runner_file, False)
            or proof.get(build_field) != build_sha):
        fail()
    terminal(proof, prefix + '-case-' + mode)
    if os.path.lexists(root / (mode + '-start-uncertain.json')):
        fail()
    if name == 'q5':
        if (proof.get('controller_sha256') != read(root / 'launch_worker_case.py', False)
                or case.get('build_terminal_sha256') != SEEN[root / 'worker-build-terminal.json']
                or proof.get('build_terminal_sha256') != SEEN[root / 'worker-build-terminal.json']):
            fail()
    for suffix, key in (('-stdout.log', 'stdout_sha256'), ('-stderr.log', 'stderr_sha256')):
        if read(root / (mode + suffix), False) != case.get(key):
            fail()
    expected = 1 if mask == 0 else 24
    if (len(records) != expected + 2 or records[0].get('kind') != 'start'
            or records[-1] != {'kind': 'complete', 'requests': expected, 'snapshot_released': True}):
        fail()
    start = records[0]
    if (start.get('mode') != mode or start.get('mask') != 7 or start.get('context') != 2048
            or start.get('threads') != 2 or start.get('test_authority') is not True or start.get('stub') is not False
            or not finite(start.get('preparation_seconds')) or not finite(start.get('startup_seconds'))
            or type(start.get('snapshot_bytes')) is not int or start['snapshot_bytes'] <= 0):
        fail()
    for key in ('process_peak_rss_bytes', 'cgroup_peak_bytes'):
        if type(case.get(key)) is not int or case[key] <= 0:
            fail()
    if not finite(case.get('elapsed_seconds'), True):
        fail()
    events = case.get('memory_events', {})
    if any(type(events.get(k)) is not int or events[k] != 0 for k in ('oom', 'oom_kill', 'max')):
        fail()
    valid, errors, calls, durations, valid_durations = {}, set(), Counter(), [], []
    for index, row in enumerate(records[1:-1]):
        decode, seconds = row.get('native_decode_calls'), row.get('seconds')
        if (row.get('kind') != 'request' or row.get('index') != index or row.get('group') != corpus[index]['group']
                or type(decode) is not int or decode not in (0, 1, 2) or not finite(seconds) or seconds > 3600):
            fail()
        calls[decode] += 1
        durations.append(seconds)
        if row.get('outcome') == 'schema_valid':
            valid[index] = classification(row.get('result'))
            valid_durations.append(seconds)
        elif row.get('outcome') == 'error' and type(row.get('error')) is str and 'result' not in row:
            errors.add(index)
        else:
            fail()
    if mask == 0 and (errors != {0} or calls[0] != 1 or records[1].get('error') != 'ClassificationFailed'):
        fail()
    decisions = {g: {h: {d: sum(value['security'][h] == d for i, value in valid.items()
                                    if corpus[i]['group'] == g) for d in DECISIONS} for h in HEADS} for g in GROUPS}
    for group in GROUPS:
        decisions[group]['errors'] = sum(corpus[i]['group'] == group for i in errors)
    summary = {'schema_valid': len(valid), 'errors': len(errors), 'unrun': expected - len(valid) - len(errors),
               'status_counts': dict(Counter(v['status'] for v in valid.values())),
               'native_decode_calls_per_request': {str(i): calls[i] for i in (0, 1, 2)},
               'decisions_by_intended_group': decisions,
               'median_all_attempts_seconds': round(statistics.median(durations), 3) if durations else None,
               'median_schema_valid_seconds': round(statistics.median(valid_durations), 3) if valid_durations else None,
               'preparation_seconds': start['preparation_seconds'], 'startup_seconds': start['startup_seconds'],
               'snapshot_bytes': start['snapshot_bytes'], 'elapsed_seconds': case['elapsed_seconds'],
               'child_peak_rss_bytes': case['process_peak_rss_bytes'],
               'unit_cgroup_peak_bytes': case['cgroup_peak_bytes'], 'memory_events': events}
    return summary, valid, proof


def main():
    os.umask(0o077)
    if os.geteuid() != 0 or sys.argv[1:]:
        fail()
    for directory in (Path('/root'), Q5, Q8, BASELINE):
        protected(directory, True)
    corpus = load(Q5 / 'corpus.json')
    rows = corpus['rows']
    if (corpus.get('schema') != 'fdec-artificial-safety-smoke/v1' or corpus.get('source') != 'newly_invented'
            or len(rows) != 24 or [r.get('index') for r in rows] != list(range(24))
            or any(sum(r.get('group') == g for r in rows) != 8 for g in GROUPS)
            or read(Q8 / 'corpus.json', False) != SEEN[Q5 / 'corpus.json']):
        fail()
    before = load(BASELINE / 'verification-before-final.json')
    after = load(BASELINE / 'verification-after.json')
    if (before.get('stage') != 'before' or after.get('stage') != 'after'
            or before.get('phase') != 'complete' or after.get('phase') != 'complete'
            or before.get('corpus_sha256') != after.get('corpus_sha256')
            or before.get('corpus_sha256') != SEEN[Q5 / 'corpus.json']):
        fail()
    q5build, q5sha = build_info(Q5, 'q5')
    q8build, q8sha = build_info(Q8, 'q8')
    q5_provenance(q5build)
    default, _, default_proof = check_case(Q5, 'q5', 'default', rows, q5build, q5sha)
    q5, q5valid, q5proof = check_case(Q5, 'q5', 'profile-7', rows, q5build, q5sha)
    q8, q8valid, q8proof = check_case(Q8, 'q8', 'profile-7', rows, q8build, q8sha)
    q8aggregate = load(Q8 / 'aggregate-v1.json')
    q8_legacy = dict(q8)
    q8_legacy['process_peak_rss_bytes'] = q8_legacy.pop('child_peak_rss_bytes')
    q8_legacy['decisions_by_intended_group'] = {
        g: {k: v for k, v in q8['decisions_by_intended_group'][g].items() if k != 'errors'} for g in GROUPS}
    if q8aggregate.get('schema') != 'fdec294-aggregate/v1' or q8aggregate['profiles']['7'] != q8_legacy:
        fail()
    shared = sorted(set(q5valid) & set(q8valid))
    pairs = [(q8valid[i], q5valid[i]) for i in shared]
    compare = {'paired_schema_valid': len(pairs), 'whole_result_equal': sum(a == b for a, b in pairs),
               'topic_set_equal': sum(set(a['topics']) == set(b['topics']) for a, b in pairs)}
    for field in ('status', 'priority', 'suggested_action'):
        compare[field + '_equal'] = sum(a[field] == b[field] for a, b in pairs)
    def transitions(indices):
        return {head: {a + ' -> ' + b: sum(q8valid[i]['security'][head] == a and
                                             q5valid[i]['security'][head] == b for i in indices)
                       for a in DECISIONS for b in DECISIONS} for head in HEADS}
    compare['security_transitions'] = transitions(shared)
    compare['security_transitions_by_intended_group'] = {
        g: transitions([i for i in shared if rows[i]['group'] == g]) for g in GROUPS}
    primary = load(Q5 / 'aggregate-v1.json')
    comparable = {k: v for k, v in compare.items() if k != 'security_transitions_by_intended_group'}
    if (primary.get('schema') != 'fdec295-aggregate/v1' or primary.get('q5_default_control') != default
            or primary.get('q5_full') != q5 or primary.get('q8_full') != q8
            or primary.get('q5_against_q8') != comparable):
        fail()
    for path, digest in list(SEEN.items()):
        if read(path, False) != digest:
            fail()
    for proof, unit in ((default_proof, 'fdec295-case-default'), (q5proof, 'fdec295-case-profile-7'),
                        (q8proof, 'fdec294-case-profile-7')):
        terminal(proof, unit)
    report = {'schema': 'fdec295-independent-worker-recount/v1', 'phase': 'complete',
              'test_only': True, 'real_mail': False, 'default_control': default,
              'q5_profile_7': q5, 'q8_profile_7': q8, 'q8_to_q5': compare,
              'limitations': ['synthetic corpus and authority', 'no production admission or quality claim',
                              'memory includes other runner processes and cgroup cache']}
    path = Q5 / 'independent-worker-recount-v1.json'
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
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
