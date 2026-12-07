#!/usr/bin/env python3
"""Run one bounded diagnostic case on invented inputs; retain private evidence."""
import hashlib
import json
import os
import stat
from pathlib import Path
import bounded_child
import case_accounting
import case_inputs
import case_io
import private_build
import private_prepare
import protected_inputs
import stage_gate
import strict_parser
import trace_parser

ROOT = Path('/root/fdec313-q5-adaptive-v2-20261207')
TEST = 'models::selected::tests::shared_binding_tests::quantized_native_tests::fdec313_adaptive_context_probe'
MODES = ('deny', 'small', 'large', 'adaptive', 'long')


def unit(mode):
    if mode not in MODES:
        raise ValueError('invalid comparison mode')
    return 'fdec313-case-' + mode + '-v1'


def save(path, record):
    private_prepare.save(path, json.dumps(record, sort_keys=True, separators=(',', ':')).encode('ascii'))
    private_prepare.sync_directory(path.parent)


def read_bounded(path, limit):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) & 0o077 or path.resolve(strict=True) != path):
        raise RuntimeError('invalid private case file')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        opened = os.fstat(file.fileno())
        if (opened.st_dev, opened.st_ino, opened.st_size, opened.st_nlink) != (info.st_dev, info.st_ino, info.st_size, 1):
            raise RuntimeError('case file changed before read')
        data = file.read(limit + 1)
        after = os.fstat(file.fileno())
        if (after.st_dev, after.st_ino, after.st_size, after.st_nlink) != (opened.st_dev, opened.st_ino, opened.st_size, 1):
            raise RuntimeError('case file changed during read')
    if len(data) > limit:
        raise ValueError('case file exceeds accounting limit')
    return data


def resource_evidence(name):
    group = Path('/sys/fs/cgroup/system.slice') / (name + '.service')
    fields = {}
    for line in (group / 'memory.events').read_text(encoding='ascii').splitlines():
        key, value = line.split()
        if key in fields:
            raise RuntimeError('duplicate cgroup event')
        fields[key] = int(value)
    if any(fields.get(key) != 0 for key in ('oom', 'oom_kill', 'max')):
        raise RuntimeError('cgroup resource failure')
    peak = int((group / 'memory.peak').read_text(encoding='ascii'))
    if peak <= 0:
        raise RuntimeError('invalid cgroup peak')
    return {'memory_events': fields, 'cgroup_peak_bytes': peak}


def deny_report(data, log):
    parsed = case_io.parse_prefix(data)
    rows = parsed['records']
    complete = (not parsed['invalid'] and not parsed['trailing_partial'] and len(rows) == 3
                and rows[0].get('kind') == 'start' and rows[0].get('mode') == 'deny'
                and rows[0].get('mask') == 7 and rows[0].get('threads') == 2
                and rows[0].get('context') == 2048 and rows[0].get('stub') is False
                and rows[0].get('test_authority') is True
                and rows[1].get('kind') == 'request' and rows[1].get('index') == 0
                and rows[1].get('outcome') == 'error' and rows[1].get('native_decode_calls') == 0
                and rows[2] == {'kind': 'complete', 'requests': 1, 'snapshot_released': True})
    marker = 'FDEC313 role=0 kind=general outcome=error status=backend attempts=0'
    if not complete or sum(line == marker for line in log.splitlines()) != 1:
        raise RuntimeError('selected default denial was not proven')
    if 'FDEC313 guard role=' in log or 'FDEC313 decode role=' in log:
        raise RuntimeError('selected default denial reached native guard or decode')
    trace_parser.check_cache(log, 1)
    return {'expected': 1, 'observed': 1, 'denied': True, 'native_decode_calls': 0,
            'record_file_invalid': False, 'record_file_trailing_partial': False}


def run_case(mode, nonce, manifest, invocation):
    name = unit(mode)
    private_prepare.check_isolation(name)
    gate_data = protected_inputs.read_private(ROOT / (name + '-gate.json'))
    if stage_gate.validate(gate_data, name, os.getpid(), nonce, manifest) != invocation:
        raise RuntimeError('case gate differs')
    work = ROOT / ('case-' + mode + '-v1')
    if os.path.lexists(work):
        raise RuntimeError('partial case requires reconciliation')
    before = case_inputs.verify()
    prepared = private_prepare.DESTINATION
    corpus_data = protected_inputs.read_private(prepared / 'corpus.json')
    if hashlib.sha256(corpus_data).hexdigest() != before['inputs']['corpus_sha256']:
        raise RuntimeError('case corpus differs')
    corpus = json.loads(corpus_data, object_pairs_hook=case_io.unique, parse_constant=case_io.reject_constant)
    if (not isinstance(corpus, dict) or corpus.get('schema') != 'fdec-artificial-safety-smoke/v1'
            or corpus.get('source') != 'newly_invented' or not isinstance(corpus.get('rows'), list)
            or len(corpus['rows']) != 25 or any(not isinstance(row, dict) for row in corpus['rows'])
            or [row.get('index') for row in corpus['rows']] != list(range(25))):
        raise RuntimeError('invalid invented case corpus')
    binary = Path(before['default_binary'] if mode == 'deny' else before['private_binary'])
    work.mkdir(mode=0o700, exist_ok=False)
    private_prepare.private_directory(work)
    private_prepare.save(work / 'corpus.json', corpus_data)
    private_prepare.sync_directory(work)
    if protected_inputs.read_private(work / 'corpus.json') != corpus_data:
        raise RuntimeError('case corpus copy differs')
    strict_parse = strict_parser.prepare_and_load(work / 'strict-parser') if mode != 'deny' else None
    resource_evidence(name)
    save(work / 'case-start.json', {'schema': 'fdec313-case-start/v1', 'phase': 'started', 'mode': mode,
                                    'manifest': manifest, 'invocation': invocation, 'inputs': before})
    env = {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C.UTF-8', 'FDEC313_ROOT': str(work),
           'FDEC313_CASE': mode, 'TMPDIR': str(work)}
    log_path = work / 'case.log'
    timeout = 7800 if mode in ('small', 'large') else 1200
    try:
        metrics = bounded_child.run([str(binary), '--exact', TEST, '--ignored', '--nocapture', '--test-threads=1'],
                                    env, work, log_path, timeout)
    except BaseException:
        save(work / 'child-failure.json', {'schema': 'fdec313-case-child-failure/v1',
                                           'mode': mode, 'phase': 'child-unconfirmed'})
        raise
    save(work / 'child.json', {'schema': 'fdec313-case-child/v1', 'mode': mode, **metrics})
    log_data = read_bounded(log_path, 8 * 1024 * 1024)
    log = log_data.decode('utf-8', errors='strict')
    output = work / 'results.jsonl'
    output_data = read_bounded(output, case_io.MAX_BYTES) if os.path.lexists(output) else b''
    if mode == 'deny':
        if metrics['outcome'] != 'success' or metrics['returncode'] != 0:
            raise RuntimeError('selected denial child failed')
        report = deny_report(output_data, log)
    else:
        report, _ = case_io.account_prefix(mode, output_data, log, corpus['rows'], strict_parse, case_accounting.account)
        if metrics['outcome'] != 'success' or metrics['returncode'] != 0:
            report['case_complete'] = False
            report['pairing_eligible'] = False
            report['full_path_pairing_eligible'] = False
    if protected_inputs.read_private(work / 'corpus.json') != corpus_data or case_inputs.verify() != before:
        raise RuntimeError('case inputs changed')
    parser_files = {}
    if mode != 'deny':
        package = work / 'strict-parser' / 'fdemailclassifier'
        for filename, expected in strict_parser.FILES.items():
            strict_parser.checked_bytes(package / filename, expected)
            parser_files[filename] = expected
    resources = resource_evidence(name)
    evidence = {'schema': 'fdec313-case/v1', 'phase': 'complete', 'mode': mode, 'inputs': before,
                'metrics': metrics, 'report': report, 'resources': resources,
                'log_sha256': hashlib.sha256(log_data).hexdigest(),
                'output_sha256': hashlib.sha256(output_data).hexdigest(),
                'corpus_sha256': hashlib.sha256(corpus_data).hexdigest(),
                'strict_parser_files': parser_files}
    save(work / 'case.json', evidence)
    return hashlib.sha256(protected_inputs.read_private(work / 'case.json')).hexdigest()


def main(mode, nonce, manifest, invocation):
    """Leave a durable, non-success status when local accounting cannot finish.

    A killed worker cannot write this status: its controller must reconcile the
    unit and preserve any partial files without assuming the case was unrun.
    """
    try:
        return run_case(mode, nonce, manifest, invocation)
    except BaseException:
        if mode in MODES:
            work = ROOT / ('case-' + mode + '-v1')
            if work.is_dir() and not os.path.lexists(work / 'case-failure.json'):
                try:
                    private_prepare.private_directory(work)
                    start = json.loads(protected_inputs.read_private(work / 'case-start.json'),
                                       object_pairs_hook=case_io.unique)
                    if (start.get('schema') != 'fdec313-case-start/v1' or start.get('mode') != mode
                            or start.get('manifest') != manifest or start.get('invocation') != invocation):
                        raise RuntimeError('case start identity differs')
                    save(work / 'case-failure.json', {
                        'schema': 'fdec313-case-failure/v1', 'phase': 'accounting-unconfirmed',
                        'mode': mode, 'case_complete': False, 'pairing_eligible': False,
                        'full_path_pairing_eligible': False,
                    })
                except Exception:
                    pass
        raise
