#!/usr/bin/env python3
"""Run one attested capped case using the retained FDEC-313 diagnostic binary.

Only fixed, hash-bound task code is imported. All task data and records stay
root-private. The host controller must attest the live unit before releasing
the process-bound gate and reconcile every terminal, including missing output.
"""
import hashlib
import importlib.util
import json
import os
import re
import stat
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path('/root/fdec314-q5-three-gib-20261207')
CODE = ROOT / 'code-v1'
PRIOR = Path('/root/fdec313-q5-adaptive-v2-20261207')
PRIOR_CODE = PRIOR / 'case-launcher-code-v1'
PRIOR_MANIFEST = '165248e3289b1c94bc76a3d0d0c63410c36a1e650f48006ed5f974f7d662eb7a'
OWN_FILES = frozenset({'budget_control.py', 'budget_worker.py', 'budget_controller.py'})
PRIOR_FILES = frozenset({'stage_controller.py', 'stage_lifecycle.py', 'unit_properties.py', 'stage_gate.py',
    'private_service.py', 'private_prepare.py', 'protected_inputs.py', 'guard_tools.py', 'private_records.py',
    'private_build.py', 'build_inputs.py', 'build_binding.py', 'build_records.py', 'preparation_binding.py',
    'positive_control.py', 'source_identity.py', 'bounded_child.py', 'offline_registry.py', 'check_technical.py',
    'case_controller.py', 'case_service.py', 'case_runner.py', 'case_inputs.py', 'case_io.py',
    'case_accounting.py', 'case_records.py', 'build_terminal_binding.py', 'strict_parser.py', 'trace_parser.py'})
MODES = {'preflight': 'fdec314-preflight-v1', 'short': 'fdec314-short-v1', 'long': 'fdec314-long-v1'}


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise RuntimeError('duplicate code field')
        result[key] = value
    return result


def directory(path):
    info = path.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700
            or path.resolve(strict=True) != path):
        raise RuntimeError('invalid private directory')


def read(path, limit=2 * 1024 * 1024):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) != 0o600 or info.st_size > limit or path.resolve(strict=True) != path):
        raise RuntimeError('invalid private file')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        before = os.fstat(file.fileno())
        data = file.read(limit + 1)
        after = os.fstat(file.fileno())
    identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_nlink)
    if identity(info) != identity(before) or identity(before) != identity(after) or len(data) != info.st_size:
        raise RuntimeError('private file changed')
    return data


def verify_code(path, expected_manifest, names):
    directory(path)
    manifest_data = read(path / 'code-manifest.json')
    if hashlib.sha256(manifest_data).hexdigest() != expected_manifest:
        raise RuntimeError('code manifest differs')
    entries = json.loads(manifest_data, object_pairs_hook=unique)
    if (not isinstance(entries, dict) or set(entries) != names
            or {item.name for item in path.iterdir()} != names | {'code-manifest.json'}):
        raise RuntimeError('code inventory differs')
    for name in sorted(names):
        digest = entries[name]
        if (not isinstance(digest, str) or re.fullmatch(r'[0-9a-f]{64}', digest) is None
                or hashlib.sha256(read(path / name)).hexdigest() != digest):
            raise RuntimeError('code identity differs')
    return entries


def save(path, value):
    data = json.dumps(value, sort_keys=True, separators=(',', ':')).encode('ascii')
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def wait_gate(control, unit, nonce, manifest):
    deadline = time.monotonic() + 45
    path = ROOT / (unit + '-gate.json')
    while True:
        try:
            data = read(path, 2048)
        except FileNotFoundError:
            if time.monotonic() >= deadline:
                raise TimeoutError('gate unavailable')
            time.sleep(0.1)
            continue
        if time.monotonic() >= deadline:
            raise TimeoutError('gate arrived too late')
        return control.validate_gate(data, unit, os.getpid(), nonce, manifest)


def snapshot(control, unit):
    group = Path('/sys/fs/cgroup/system.slice') / (unit + '.service')
    def contents(name):
        return (group / name).read_text(encoding='ascii')
    return control.sample(contents('memory.current'), contents('memory.peak'), contents('memory.events'),
                          contents('memory.stat'), contents('memory.pressure'))


def verify_prior_cases(controller, mode):
    controller.configure('long')
    for prior_mode in ('deny', 'small' if mode == 'short' else 'adaptive'):
        unit = 'fdec313-case-' + prior_mode + '-v1'
        if os.path.lexists(PRIOR / (unit + '-intent.json')):
            raise RuntimeError('prior case intent remains')
        group = controller.base.cgroup_state(controller.lifecycle, unit)
        if group not in (controller.lifecycle.CGROUP_ABSENT, controller.lifecycle.CGROUP_EMPTY):
            raise RuntimeError('prior case cgroup is not quiescent')
        controller.verified_case(prior_mode, PRIOR_MANIFEST)


def compare(mode, corpus, parse, case_io, accountant, runner):
    case_mode = 'small' if mode == 'short' else 'adaptive'
    target = ROOT / ('case-' + case_mode + '-v1')
    baseline = PRIOR / ('case-' + case_mode + '-v1')
    results = []
    for path in (baseline, target):
        data = runner.read_bounded(path / 'results.jsonl', case_io.MAX_BYTES) if os.path.lexists(path / 'results.jsonl') else b''
        log = runner.read_bounded(path / 'case.log', 8 * 1024 * 1024).decode('utf-8', errors='strict')
        report, valid = case_io.account_prefix(case_mode, data, log, corpus, parse, accountant.account)
        results.append((report, valid))
    left, right = results
    pairs = set(left[1]) & set(right[1])
    return {'baseline_report': left[0], 'case_report': right[0], 'validated_pairs': len(pairs),
            'structurally_equal_pairs': sum(left[1][index] == right[1][index] for index in pairs),
            'security_equal_pairs': sum(left[1][index].get('security') == right[1][index].get('security') for index in pairs)}


def bound_outputs(work, case, runner):
    """Check every retained byte file against its private case proof."""
    if not isinstance(case, dict):
        raise RuntimeError('invalid case proof')
    for name, key, limit in (('case.log', 'log_sha256', 8 * 1024 * 1024),
                             ('results.jsonl', 'output_sha256', 2 * 1024 * 1024),
                             ('corpus.json', 'corpus_sha256', 2 * 1024 * 1024)):
        path = work / name
        data = b'' if name == 'results.jsonl' and not os.path.lexists(path) else runner.read_bounded(path, limit)
        if hashlib.sha256(data).hexdigest() != case.get(key):
            raise RuntimeError('case artifact differs')


def match_retained_report(report, case):
    """Apply child failure semantics before comparing a recalculated report."""
    if not isinstance(case, dict) or not isinstance(case.get('metrics'), dict) or not isinstance(report, dict):
        raise RuntimeError('invalid report input')
    if case['metrics'].get('outcome') != 'success' or case['metrics'].get('returncode') != 0:
        report['case_complete'] = False
        report['pairing_eligible'] = False
        report['full_path_pairing_eligible'] = False
    if report != case.get('report'):
        raise RuntimeError('case report changed during comparison')


def match_baseline_inputs(case, baseline):
    if not isinstance(case, dict) or not isinstance(baseline, dict):
        raise RuntimeError('invalid case identity')
    left, right = case.get('inputs'), baseline.get('inputs')
    if (not isinstance(left, dict) or not isinstance(right, dict)
            or json.dumps(left, sort_keys=True, separators=(',', ':'), allow_nan=False)
            != json.dumps(right, sort_keys=True, separators=(',', ':'), allow_nan=False)
            or not isinstance(case.get('corpus_sha256'), str)
            or re.fullmatch(r'[0-9a-f]{64}', case['corpus_sha256']) is None
            or case['corpus_sha256'] != baseline.get('corpus_sha256')):
        raise RuntimeError('case inputs differ from baseline')


def run(mode, nonce, manifest):
    if mode not in MODES or any(re.fullmatch(r'[0-9a-f]{64}', value or '') is None for value in (nonce, manifest)):
        raise ValueError('invalid stage request')
    os.umask(0o077)
    if os.geteuid() != 0 or Path(__file__).resolve(strict=True) != CODE / 'budget_worker.py':
        raise RuntimeError('worker identity differs')
    for path in (Path('/root'), ROOT, PRIOR):
        directory(path)
    verify_code(CODE, manifest, OWN_FILES)
    verify_code(PRIOR_CODE, PRIOR_MANIFEST, PRIOR_FILES)
    spec = importlib.util.spec_from_file_location('budget_control', CODE / 'budget_control.py')
    if spec is None or spec.loader is None:
        raise RuntimeError('missing budget controls')
    control = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(control)
    sys.modules['budget_control'] = control
    sys.path.insert(0, str(PRIOR_CODE))
    import private_prepare
    private_prepare.limits_ok = control.limits_ok
    unit = MODES[mode]
    private_prepare.check_isolation(unit)
    invocation = wait_gate(control, unit, nonce, manifest)
    if mode == 'preflight':
        value = {'schema': 'fdec314-preflight/v1', 'phase': 'complete', 'unit': unit,
                 'pid': os.getpid(), 'nonce': nonce, 'manifest': manifest, 'invocation': invocation,
                 'resources': snapshot(control, unit)}
        save(ROOT / 'preflight-v1.json', value)
        return
    import case_controller
    import case_runner
    import case_accounting
    import case_io
    verify_prior_cases(case_controller, mode)
    marker = ROOT / ('phase-' + mode + '-v1.json')
    save(marker, {'schema': 'fdec314-phase/v1', 'phase': 'before-input-check', 'unit': unit,
                  'pid': os.getpid(), 'nonce': nonce, 'manifest': manifest, 'invocation': invocation,
                  'resources': snapshot(control, unit)})
    case_runner.ROOT = ROOT
    case_runner.unit = lambda name: {'small': MODES['short'], 'adaptive': MODES['long']}[name]
    case_runner.stage_gate = SimpleNamespace(validate=control.validate_gate)
    samples = []
    def resources(_name):
        current = snapshot(control, unit)
        samples.append(current)
        save(ROOT / ('resources-' + mode + '-' + str(len(samples)) + '.json'), current)
        return {'memory_events': current['events'], 'cgroup_peak_bytes': current['peak_bytes'],
                'memory_stat': current['memory_stat'], 'pressure': current['pressure']}
    case_runner.resource_evidence = resources
    native = case_runner.bounded_child.run
    def measured_child(*args, **kwargs):
        current = snapshot(control, unit)
        save(ROOT / ('before-child-' + mode + '-v1.json'), current)
        try:
            return native(*args, **kwargs)
        finally:
            save(ROOT / ('after-child-' + mode + '-v1.json'), snapshot(control, unit))
    case_runner.bounded_child.run = measured_child
    case_mode = 'small' if mode == 'short' else 'adaptive'
    case_sha = case_runner.main(case_mode, nonce, manifest, invocation)
    work = ROOT / ('case-' + case_mode + '-v1')
    case_data = read(work / 'case.json')
    case = json.loads(case_data, object_pairs_hook=unique)
    if hashlib.sha256(case_data).hexdigest() != case_sha:
        raise RuntimeError('case proof changed')
    baseline_path = PRIOR / ('case-' + case_mode + '-v1') / 'case.json'
    baseline_data = read(baseline_path)
    baseline = json.loads(baseline_data, object_pairs_hook=unique)
    match_baseline_inputs(case, baseline)
    bound_outputs(work, case, case_runner)
    corpus_data = read(work / 'corpus.json')
    corpus = json.loads(corpus_data, object_pairs_hook=unique)
    parser = sys.modules.get('fdemailclassifier')
    if parser is None or Path(parser.__file__).resolve() != work / 'strict-parser' / 'fdemailclassifier' / '__init__.py':
        raise RuntimeError('strict parser identity differs')
    comparison = compare(mode, corpus['rows'], parser.parse_result, case_io, case_accounting, case_runner)
    match_retained_report(comparison['baseline_report'], baseline)
    match_retained_report(comparison['case_report'], case)
    verify_prior_cases(case_controller, mode)
    final_sample = snapshot(control, unit)
    if (read(work / 'corpus.json') != corpus_data or read(work / 'case.json') != case_data
            or read(baseline_path) != baseline_data):
        raise RuntimeError('inputs changed after comparison')
    bound_outputs(work, case, case_runner)
    verify_code(CODE, manifest, OWN_FILES)
    verify_code(PRIOR_CODE, PRIOR_MANIFEST, PRIOR_FILES)
    outcome = control.classify('success', case['metrics'], case['report'], final_sample['events'])
    result = {'schema': 'fdec314-case/v1', 'phase': 'accounted', 'unit': unit, 'mode': mode,
              'pid': os.getpid(), 'nonce': nonce, 'manifest': manifest, 'invocation': invocation,
              'case_sha256': case_sha, 'baseline_case_sha256': hashlib.sha256(baseline_data).hexdigest(),
              'metrics': case['metrics'], 'report': case['report'],
              'resources': final_sample, 'comparison': comparison, 'worker_outcome': outcome,
              'worker_full_path': outcome == 'records_complete' and control.full_path_ok(case['report'], 24 if mode == 'short' else 1)}
    save(ROOT / ('result-' + mode + '-v1.json'), result)


if __name__ == '__main__':
    try:
        if len(sys.argv) != 4:
            raise ValueError('invalid argument count')
        run(*sys.argv[1:])
    except BaseException:
        print('Capped stage failed; preserve partial evidence.', file=sys.stderr)
        raise SystemExit(1)
