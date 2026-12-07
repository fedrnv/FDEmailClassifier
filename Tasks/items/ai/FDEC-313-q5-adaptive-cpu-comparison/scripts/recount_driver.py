#!/usr/bin/env python3
"""Recount four reconciled cases inside an attested, isolated private unit."""
import hashlib
import json
import os
from pathlib import Path
import case_aggregate
import case_controller
import case_inputs
import case_recount
import case_runner
import independent_recount
import private_prepare
import private_records
import protected_inputs
import stage_gate
import strict_parser

ROOT = case_runner.ROOT
UNIT = 'fdec313-recount-v2'
DESTINATION = ROOT / 'recount-v2'
CASE_MANIFEST = '165248e3289b1c94bc76a3d0d0c63410c36a1e650f48006ed5f974f7d662eb7a'


def load(data):
    return json.loads(data, object_pairs_hook=private_records.unique_object)


def verify_cases():
    for mode in ('deny', 'small', 'large', 'adaptive', 'long'):
        unit = 'fdec313-case-' + mode + '-v1'
        if os.path.lexists(ROOT / (unit + '-intent.json')):
            raise RuntimeError('case intent remains')
        group = case_controller.base.cgroup_state(case_controller.lifecycle, unit)
        if group not in (case_controller.lifecycle.CGROUP_ABSENT, case_controller.lifecycle.CGROUP_EMPTY):
            raise RuntimeError('case cgroup is not quiescent')
        case_controller.verified_case(mode, CASE_MANIFEST)


def verify_case_inputs(case, expected):
    if not isinstance(case, dict) or case.get('inputs') != expected:
        raise RuntimeError('case inputs differ from current provenance')


def verify_denial(case, raw_results, log):
    if (case['metrics'].get('outcome') != 'success' or case['metrics'].get('returncode') != 0
            or case_runner.deny_report(raw_results, log) != case.get('report')):
        raise RuntimeError('selected denial recount differs')


def included(expected, actual):
    """Compare all primary fields, allowing additional independent diagnostics."""
    if type(expected) is not type(actual):
        return False
    if isinstance(expected, dict):
        return all(key in actual and included(value, actual[key]) for key, value in expected.items())
    if isinstance(expected, list):
        return len(expected) == len(actual) and all(included(left, right) for left, right in zip(expected, actual))
    return expected == actual


def run(nonce, manifest):
    private_prepare.check_isolation(UNIT)
    gate_data = protected_inputs.read_private(ROOT / (UNIT + '-gate.json'))
    invocation = stage_gate.validate(gate_data, UNIT, os.getpid(), nonce, manifest)
    if os.path.lexists(DESTINATION):
        raise RuntimeError('partial recount requires reconciliation')
    case_controller.configure('long')
    verify_cases()
    inputs = case_inputs.verify()
    json_inputs = load(json.dumps(inputs, sort_keys=True, separators=(',', ':')).encode('ascii'))
    corpus_data = protected_inputs.read_private(private_prepare.DESTINATION / 'corpus.json')
    if hashlib.sha256(corpus_data).hexdigest() != inputs['inputs']['corpus_sha256']:
        raise RuntimeError('recount corpus differs')
    corpus = load(corpus_data)
    if (not isinstance(corpus, dict) or corpus.get('schema') != 'fdec-artificial-safety-smoke/v1'
            or corpus.get('source') != 'newly_invented' or not isinstance(corpus.get('rows'), list)
            or len(corpus['rows']) != 25 or any(not isinstance(row, dict) for row in corpus['rows'])
            or [row.get('index') for row in corpus['rows']] != list(range(25))):
        raise RuntimeError('invalid recount corpus')
    DESTINATION.mkdir(mode=0o700, exist_ok=False)
    private_prepare.private_directory(DESTINATION)
    strict_parse = strict_parser.prepare_and_load(DESTINATION / 'strict-parser')
    cases, independent_cases = {}, {}
    for mode in ('deny', 'small', 'large', 'adaptive', 'long'):
        work = ROOT / ('case-' + mode + '-v1')
        data = protected_inputs.read_private(work / 'case.json')
        case = load(data)
        verify_case_inputs(case, json_inputs)
        child = load(protected_inputs.read_private(work / 'child.json'))
        expected_child = {'schema': 'fdec313-case-child/v1', 'mode': mode, **case['metrics']}
        if child != expected_child:
            raise RuntimeError('case child metrics differ')
        raw_log = case_runner.read_bounded(work / 'case.log', 8 * 1024 * 1024)
        raw_path = work / 'results.jsonl'
        raw_results = case_runner.read_bounded(raw_path, 2 * 1024 * 1024) if os.path.lexists(raw_path) else b''
        log = raw_log.decode('utf-8', errors='strict')
        if mode == 'deny':
            verify_denial(case, raw_results, log)
        else:
            cases[mode] = case_recount.recount(mode, case, raw_results, log, corpus['rows'], strict_parse)
            independent_cases[mode] = {'data': raw_results, 'log': log, 'metrics': case['metrics'],
                                       'resources': case['resources']}
    result = case_aggregate.aggregate(cases)
    independent, independent_public = independent_recount.recount(independent_cases, corpus['rows'], strict_parse)
    public = case_aggregate.public_summary(result)
    if not included(result, independent) or not included(public, independent_public):
        raise RuntimeError('independent recount disagrees')
    for filename, digest in strict_parser.FILES.items():
        strict_parser.checked_bytes(DESTINATION / 'strict-parser' / 'fdemailclassifier' / filename, digest)
    verify_cases()
    if (case_inputs.verify() != inputs
            or protected_inputs.read_private(private_prepare.DESTINATION / 'corpus.json') != corpus_data
            or protected_inputs.read_private(ROOT / (UNIT + '-gate.json')) != gate_data):
        raise RuntimeError('recount inputs changed')
    evidence = {'schema': 'fdec313-private-recount/v1', 'phase': 'complete', 'unit': UNIT,
                'pid': os.getpid(), 'nonce': nonce, 'manifest': manifest, 'invocation': invocation,
                'case_manifest': CASE_MANIFEST, 'private_aggregate': result,
                'independent_aggregate': independent, 'public_candidate': public,
                'independent_public': independent_public,
                'parser_files': strict_parser.FILES}
    private_prepare.save(DESTINATION / 'recount.json',
                         json.dumps(evidence, sort_keys=True, separators=(',', ':')).encode('ascii'))
    private_prepare.sync_directory(DESTINATION)
    return hashlib.sha256(protected_inputs.read_private(DESTINATION / 'recount.json')).hexdigest()
