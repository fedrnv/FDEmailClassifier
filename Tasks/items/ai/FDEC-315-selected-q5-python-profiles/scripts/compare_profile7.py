#!/usr/bin/env python3
"""Compare protected paired invented Q5 outputs and publish only aggregates."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import statistics
import sys

ROOT = Path('/root/fdec315-selected-q5-python-20261207')
OLD = Path('/root/fdec313-q5-adaptive-v2-20261207')
EXPECTED_INVOCATION = '73d2d6cc6524478a98aa5856c2843262'
BASELINE_MANIFEST = '165248e3289b1c94bc76a3d0d0c63410c36a1e650f48006ed5f974f7d662eb7a'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate evidence key')
        result[key] = value
    return result


def verify_baseline(case_bytes, receipt_bytes, terminal_bytes, gate_bytes, results_bytes, corpus_bytes):
    case, receipt, terminal, gate = (json.loads(value, object_pairs_hook=unique)
                                      for value in (case_bytes, receipt_bytes, terminal_bytes, gate_bytes))
    unit = 'fdec313-case-small-v1'
    if (gate.get('schema') != 'fdec313-stage-gate/v1' or gate.get('unit') != unit
            or gate.get('manifest') != BASELINE_MANIFEST
            or type(gate.get('pid')) is not int or not 1 < gate['pid'] <= 4294967295
            or any(not isinstance(gate.get(key), str) or re.fullmatch(pattern, gate[key]) is None
                   for key, pattern in (('nonce', r'[0-9a-f]{64}'), ('manifest', r'[0-9a-f]{64}'),
                                        ('invocation', r'[0-9a-f]{32}')))):
        raise ValueError('baseline gate differs')
    identity = {key: gate[key] for key in ('nonce', 'manifest', 'invocation')}
    if receipt != {'schema': 'fdec313-case-completion/v1', 'phase': 'accounted', 'unit': unit,
                   'pid': gate['pid'], **identity, 'case_sha256': sha(case_bytes)}:
        raise ValueError('baseline receipt differs')
    state = terminal.get('terminal_state', {})
    if (terminal.get('schema') != 'fdec313-stage-terminal/v1' or terminal.get('phase') != 'complete'
            or terminal.get('unit') != unit or any(terminal.get(key) != value for key, value in identity.items())
            or terminal.get('case_sha256') != sha(case_bytes)
            or terminal.get('artifact_sha256') != sha(receipt_bytes)
            or terminal.get('gate_sha256') != sha(gate_bytes)
            or terminal.get('cgroup_state') not in ('absent', 'empty')
            or any(state.get(key) != value for key, value in
                   {'LoadState': 'loaded', 'ActiveState': 'active', 'SubState': 'exited',
                    'Result': 'success', 'ExecMainCode': '1', 'ExecMainStatus': '0',
                    'ControlGroup': '', 'InvocationID': gate['invocation']}.items())):
        raise ValueError('baseline terminal differs')
    report, metrics = case.get('report', {}), case.get('metrics', {})
    if (case.get('schema') != 'fdec313-case/v1' or case.get('phase') != 'complete'
            or case.get('mode') != 'small' or metrics.get('outcome') != 'success'
            or type(metrics.get('returncode')) is not int or metrics['returncode'] != 0
            or any(report.get(key) is not True for key in
                   ('case_complete', 'pairing_eligible', 'full_path_pairing_eligible'))
            or type(report.get('all_roles_completed')) is not int or report['all_roles_completed'] != 24
            or case.get('output_sha256') != sha(results_bytes) or case.get('corpus_sha256') != sha(corpus_bytes)):
        raise ValueError('baseline case differs')


def pairs(old_rows, current_rows):
    def selected(rows, expected_outcome):
        entries = [row for row in rows if isinstance(row, dict) and row.get('kind') == 'request']
        if (len(entries) != 24 or any(type(row.get('index')) is not int or row['index'] != index
                or row.get('outcome') != expected_outcome or not isinstance(row.get('result'), dict)
                for index, row in enumerate(entries))):
            raise ValueError('incomplete paired request records')
        return entries
    previous, current = selected(old_rows, 'schema_valid'), selected(current_rows, 'valid')
    security = ('spam', 'phishing', 'malware')
    if any(not isinstance(row['result'].get('security'), dict)
           or any(row['result']['security'].get(field) not in ('unknown', 'clear', 'flagged') for field in security)
           for row in previous + current):
        raise ValueError('invalid paired security fields')
    durations = [row.get('seconds') for row in current]
    if any(type(value) not in (int, float) or not math.isfinite(value) or value < 0 for value in durations):
        raise ValueError('invalid current timing')
    return {'pairs': 24,
            'identical_results': sum(a['result'] == b['result'] for a, b in zip(previous, current)),
            'identical_security': sum(a['result']['security'] == b['result']['security'] for a, b in zip(previous, current)),
            'security_fields_equal': {field: sum(a['result']['security'][field] == b['result']['security'][field]
                                                for a, b in zip(previous, current)) for field in security},
            'current_median_seconds': statistics.median(durations)}


def main():
    if os.geteuid() != 0 or len(sys.argv) != 1:
        raise RuntimeError('invalid paired recount')
    if sha((ROOT / 'guard_check.py').read_bytes()) != '419ff316e9a52becb409a0df49a7185fe53a6cd656bea2b636844b7b62da2945':
        raise RuntimeError('guard verifier differs')
    sys.path.insert(0, str(ROOT))
    import guard_check
    folder, old_folder = ROOT / 'case-7-v1', OLD / 'case-small-v1'
    paths = {'old_case': old_folder / 'case.json', 'old_receipt': old_folder / 'stage-completion.json',
             'old_terminal': OLD / 'fdec313-case-small-v1-terminal.json',
             'old_gate': OLD / 'fdec313-case-small-v1-gate.json',
             'old_results': old_folder / 'results.jsonl', 'old_corpus': old_folder / 'corpus.json',
             'current_corpus': OLD / 'private-prepared-v1/corpus.json',
             'new_recount': folder / 'recount-v1.json', 'new_records': folder / 'records.jsonl',
             'new_trace': folder / 'trace.log'}
    # These retained records are small; the exact tuple/model hashes remain private.
    data = {key: guard_check.private_read(path) for key, path in paths.items()}
    verify_baseline(*(data[key] for key in ('old_case', 'old_receipt', 'old_terminal', 'old_gate',
                                             'old_results', 'old_corpus')))
    if data['old_corpus'] != data['current_corpus']:
        raise RuntimeError('paired corpora differ')
    new = json.loads(data['new_recount'], object_pairs_hook=unique)
    if (new.get('case') != '7' or new.get('mask') != 7 or new.get('invocation') != EXPECTED_INVOCATION
            or new.get('records_sha256') != sha(data['new_records']) or new.get('trace_sha256') != sha(data['new_trace'])
            or new.get('summary', {}).get('inputs') != 24):
        raise RuntimeError('current case evidence differs')
    old_rows = [json.loads(line) for line in data['old_results'].splitlines()]
    new_rows = [json.loads(line) for line in data['new_records'].splitlines()]
    summary = pairs(old_rows, new_rows)
    summary['current_full_paths'] = new['summary']['full_paths']
    summary['current_fallbacks'] = new['summary']['fallbacks']
    summary['current_retries'] = new['summary']['retries']
    if any(guard_check.private_read(path) != data[key] for key, path in paths.items()):
        raise RuntimeError('paired evidence changed')
    output = folder / 'paired-summary-v1.json'
    fd = os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as stream:
        json.dump(summary, stream, sort_keys=True, separators=(',', ':'))
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())
    print('Paired invented Q5 results:', summary)


if __name__ == '__main__':
    main()
