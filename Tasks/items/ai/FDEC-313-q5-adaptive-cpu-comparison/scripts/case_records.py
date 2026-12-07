#!/usr/bin/env python3
"""Validate a case receipt and bind retained files; do not publish records."""
import hashlib
import json
import math
import os
import re
from pathlib import Path
import private_records
import strict_parser

ROOT = Path('/root/fdec313-q5-adaptive-v2-20261207')
MODES = ('deny', 'small', 'large', 'adaptive', 'long')


def verify(mode, receipt_data, case_data, pid, nonce, manifest, invocation, sha_file):
    if (mode not in MODES or type(pid) is not int or not 1 < pid <= 4294967295
            or not isinstance(nonce, str) or re.fullmatch(r'[0-9a-f]{64}', nonce) is None
            or not isinstance(manifest, str) or re.fullmatch(r'[0-9a-f]{64}', manifest) is None
            or not isinstance(invocation, str) or re.fullmatch(r'[0-9a-f]{32}', invocation) is None):
        raise ValueError('invalid case identity')
    digest = hashlib.sha256(case_data).hexdigest()
    receipt = json.loads(receipt_data, object_pairs_hook=private_records.unique_object)
    unit = 'fdec313-case-' + mode + '-v1'
    if receipt != {'schema': 'fdec313-case-completion/v1', 'phase': 'accounted', 'unit': unit,
                   'pid': pid, 'nonce': nonce, 'manifest': manifest, 'invocation': invocation,
                   'case_sha256': digest}:
        raise ValueError('case receipt differs')
    case = json.loads(case_data, object_pairs_hook=private_records.unique_object)
    fields = {'schema', 'phase', 'mode', 'inputs', 'metrics', 'report', 'resources', 'log_sha256',
              'output_sha256', 'corpus_sha256', 'strict_parser_files'}
    if (not isinstance(case, dict) or set(case) != fields or case['schema'] != 'fdec313-case/v1'
            or case['phase'] != 'complete' or case['mode'] != mode or not isinstance(case['inputs'], dict)
            or not isinstance(case['report'], dict)):
        raise ValueError('case proof differs')
    metrics = case['metrics']
    metric_fields = {'outcome', 'returncode', 'elapsed_seconds', 'child_peak_rss_bytes',
                     'child_user_seconds', 'child_system_seconds'}
    if (not isinstance(metrics, dict) or set(metrics) != metric_fields
            or metrics['outcome'] not in ('success', 'failure', 'timeout')
            or type(metrics['returncode']) is not int or type(metrics['child_peak_rss_bytes']) is not int
            or metrics['child_peak_rss_bytes'] < 0
            or any(type(metrics[key]) not in (int, float) or not math.isfinite(metrics[key]) or metrics[key] < 0
                   for key in ('elapsed_seconds', 'child_user_seconds', 'child_system_seconds'))
            or (metrics['outcome'] == 'success' and metrics['returncode'] != 0)
            or (metrics['outcome'] == 'failure' and metrics['returncode'] == 0)):
        raise ValueError('case child metrics differ')
    resources = case['resources']
    if (not isinstance(resources, dict) or set(resources) != {'memory_events', 'cgroup_peak_bytes'}
            or type(resources['cgroup_peak_bytes']) is not int or resources['cgroup_peak_bytes'] <= 0
            or not isinstance(resources['memory_events'], dict)
            or any(type(resources['memory_events'].get(key)) is not int or resources['memory_events'][key] != 0
                   for key in ('oom', 'oom_kill', 'max'))):
        raise ValueError('case resource proof differs')
    work = ROOT / ('case-' + mode + '-v1')
    for name, key in (('case.log', 'log_sha256'), ('results.jsonl', 'output_sha256'), ('corpus.json', 'corpus_sha256')):
        value = case[key]
        absent_output = name == 'results.jsonl' and not os.path.lexists(work / name)
        actual = hashlib.sha256(b'').hexdigest() if absent_output else sha_file(work / name)
        if not isinstance(value, str) or re.fullmatch(r'[0-9a-f]{64}', value) is None or actual != value:
            raise ValueError('case artifact differs')
    if metrics['outcome'] != 'success' or metrics['returncode'] != 0:
        if any(case['report'].get(key) is not False for key in
               ('case_complete', 'pairing_eligible', 'full_path_pairing_eligible')):
            raise ValueError('failed child marked as pairable')
    if mode == 'deny':
        if metrics['outcome'] != 'success' or case['report'].get('denied') is not True:
            raise ValueError('selected default denial not established')
        if case['strict_parser_files'] != {}:
            raise ValueError('unexpected parser in denial')
    else:
        if case['strict_parser_files'] != strict_parser.FILES:
            raise ValueError('parser inventory differs')
        for name, parser_digest in case['strict_parser_files'].items():
            if not isinstance(parser_digest, str) or re.fullmatch(r'[0-9a-f]{64}', parser_digest) is None:
                raise ValueError('invalid parser digest')
            if sha_file(work / 'strict-parser' / 'fdemailclassifier' / name) != parser_digest:
                raise ValueError('parser artifact differs')
    return {'receipt_sha256': hashlib.sha256(receipt_data).hexdigest(), 'case_sha256': digest}
