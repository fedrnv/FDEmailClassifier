#!/usr/bin/env python3
"""Exercise case accounting against the real pinned parser on synthetic data."""
import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import case_accounting
import strict_parser
from test_case_accounting import fixture


def main():
    if len(sys.argv) != 2:
        raise RuntimeError('invalid synthetic integration request')
    parse = strict_parser.prepare_and_load(Path(sys.argv[1]))
    corpus, rows, log = fixture()
    sample = ('{"schema_version":"1","status":"classified","topics":["work","finance"],'
              '"priority":"high","security":{"spam":"clear","phishing":"unknown",'
              '"malware":"unknown"},"suggested_action":"review"}')
    for row in rows[1:-1]:
        row['result'] = json.loads(sample)
    report, private = case_accounting.account('small', rows, log, corpus, parse)
    if (report['schema_valid'] != 24 or report['all_roles_completed'] != 24
            or not report['full_path_pairing_eligible'] or len(private) != 24):
        raise RuntimeError('valid synthetic controls did not pass')
    invalid = copy.deepcopy(rows)
    for row in invalid[1:-1]:
        row['result'] = {'sample': 'synthetic'}
    report, private = case_accounting.account('small', invalid, log, corpus, parse)
    if report['invalid'] != 24 or report['schema_valid'] != 0 or private:
        raise RuntimeError('invalid synthetic controls were accepted')
    print('Pinned parser and case-accounting positive/negative controls passed.')


if __name__ == '__main__':
    main()
