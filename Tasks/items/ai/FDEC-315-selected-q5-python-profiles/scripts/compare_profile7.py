#!/usr/bin/env python3
"""Compare protected paired invented Q5 outputs and publish only aggregates."""
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import sys

ROOT = Path('/root/fdec315-selected-q5-python-20261207')
OLD = Path('/root/fdec313-q5-adaptive-v2-20261207')
EXPECTED_INVOCATION = '73d2d6cc6524478a98aa5856c2843262'


def sha(data):
    return hashlib.sha256(data).hexdigest()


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
    sys.path.insert(0, str(ROOT))
    import guard_check
    folder, old_folder = ROOT / 'case-7-v1', OLD / 'case-small-v1'
    paths = {'old_case': old_folder / 'case.json', 'old_receipt': old_folder / 'stage-completion.json',
             'old_terminal': OLD / 'fdec313-case-small-v1-terminal.json',
             'old_results': old_folder / 'results.jsonl', 'old_corpus': old_folder / 'corpus.json',
             'new_recount': folder / 'recount-v1.json', 'new_records': folder / 'records.jsonl',
             'new_trace': folder / 'trace.log'}
    # These retained records are small; the exact tuple/model hashes remain private.
    data = {key: guard_check.private_read(path) for key, path in paths.items()}
    old_case, old_terminal = json.loads(data['old_case']), json.loads(data['old_terminal'])
    new = json.loads(data['new_recount'])
    if (old_case.get('mode') != 'small' or old_case.get('metrics', {}).get('outcome') != 'success'
            or old_case.get('report', {}).get('full_path_pairing_eligible') is not True
            or old_case.get('output_sha256') != sha(data['old_results'])
            or old_case.get('corpus_sha256') != sha(data['old_corpus'])
            or old_terminal.get('unit') != 'fdec313-case-small-v1' or old_terminal.get('phase') != 'complete'
            or old_terminal.get('case_sha256') != sha(data['old_case'])
            or old_terminal.get('artifact_sha256') != sha(data['old_receipt'])):
        raise RuntimeError('retained baseline evidence differs')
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
