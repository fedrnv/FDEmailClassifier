#!/usr/bin/env python3
"""Validate complete paired cases and write aggregate counts only."""
import hashlib
import json
import os
import resource
import stat
import statistics
import sys
import types
from pathlib import Path

ROOT = Path('/root/fdec287-shared-quantized-20261206')
COMMON_SHA = 'd485aa7c0f71526fbd2785023c903205af73f4dabab1c0c0a52c5b65d458de34'
RUNNER_SHA = '79713841af5872ac4d87ed2ede2a1229e1811a08efb09ff1cdfe8a906c257040'
CONTROLLER_SHA = 'c8b202265665486a2c691ce6884723a21f2ba863196dbfbf80b6107ba0037d0e'
OLD_AGG_SHA = '9692a31d0749f5ab2bd162fd9be0b875bbe6b09e194899dae8f7ea51fff7b81c'
LEGACY_SHA = '683d3cc8437e7f23d1426e1081c44fc0d2bc562084c5ddbd5a1df64d2dbfe780'
WRAPPER_SHA = 'f9ce121a4499f6d039333d761c428a3a52c40c6a999af0e8e9bc7bf9fec319ab'


def load_common():
    for path in (Path('/root'), ROOT):
        info = path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700 or path.resolve(strict=True) != path:
            raise RuntimeError('invalid private bootstrap directory')
    path = ROOT/'common.py'
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077 or info.st_size > 65536:
            raise RuntimeError('invalid private bootstrap file')
        data = source.read(65537)
    if len(data) != info.st_size or hashlib.sha256(data).hexdigest() != COMMON_SHA:
        raise RuntimeError('private bootstrap changed')
    loaded = types.ModuleType('fdec287_common'); loaded.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), loaded.__dict__)
    return loaded


common = load_common()


def quiet_unit(unit):
    group = Path('/sys/fs/cgroup/system.slice')/(unit+'.service')
    if group.exists():
        events = dict(line.split() for line in (group/'cgroup.events').read_text(encoding='ascii').splitlines())
        if events.get('populated') != '0':
            raise RuntimeError('case unit is still populated')


def secure_parser():
    package = Path('/root/fdec279-private-v3-20261205/pkg-private')
    module = package/'fdemailclassifier'; wrapper = module/'__init__.py'; native = module/'_native.so'
    for path in (package.parent,package,module): common.private(path,directory=True)
    for path in (wrapper,native,package.parent/'private.sha256'): common.private(path)
    wrapper_sha = hashlib.sha256(wrapper.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
    native_sha = common.sha(native)
    reference = package.parent/'private.sha256'
    if os.path.lexists(module/'__pycache__') or wrapper_sha != WRAPPER_SHA or native_sha != reference.read_text(encoding='ascii').strip():
        raise RuntimeError('private strict parser changed')
    sys.path.insert(0,str(package)); import fdemailclassifier as fdec
    if Path(fdec.__file__).resolve() != wrapper or Path(fdec._native.__file__).resolve() != native:
        raise RuntimeError('unexpected parser module')
    return fdec, (wrapper_sha,native_sha,common.sha(reference))


def summarize(cases, parser, fdec):
    summary = {'phase':'complete','real_mail':False,'modes':{},'paired':{},'security':{}}
    for name,(record,parsed) in cases.items():
        counts = {}
        for role in (0,1):
            rows = [r for r in parsed['records'][:48] if r['role'] == role]
            checks = [parser.parse_schema(fdec,r) for r in rows]
            repeat = [r for r in parsed['records'][48:] if r['role'] == role]
            first = rows[0]
            repeat_checks = [parser.parse_schema(fdec,r) for r in repeat]
            first_check = parser.parse_schema(fdec,first)
            counts[str(role)] = {'samples':len(rows),
                'valid':sum(label == 'valid' for label,_ in checks),
                'native_error':sum(label == 'native_error' for label,_ in checks),
                'unfinished':sum(label == 'unfinished' for label,_ in checks),
                'invalid_schema':sum(label == 'invalid_schema' for label,_ in checks),
                'repeat_raw_equal_including_errors':sum((r['code'],r['ended'],r['raw']) == (first['code'],first['ended'],first['raw']) for r in repeat),
                'repeat_valid':sum(label == 'valid' for label,_ in repeat_checks),
                'repeat_native_error':sum(label == 'native_error' for label,_ in repeat_checks),
                'repeat_unfinished':sum(label == 'unfinished' for label,_ in repeat_checks),
                'repeat_invalid_schema':sum(label == 'invalid_schema' for label,_ in repeat_checks),
                'repeat_valid_raw_equal':sum(first_check[0] == check[0] == 'valid' and first['raw'] == r['raw'] for check,r in zip(repeat_checks,repeat))}
        summary['modes'][name] = {'roles':counts,'model_bytes':record['model_bytes'],
            'model_and_adapter_bytes':record['model_and_adapter_bytes'],
            'process_peak_rss_bytes':record['process_peak_rss_bytes'],'cgroup_peak_bytes':record['cgroup_peak_bytes'],
            'preparation_seconds':record['preparation_seconds'],'startup_seconds':parsed['startup_us']/1e6,
            'median_provider_seconds':statistics.median(r['micros'] for r in parsed['records'][:48])/1e6}
        summary['security'][name+'_before_after'] = parser.security_diff(parsed['first'],parsed['last'],1024)
    for name in ('q8','q4'):
        baseline, candidate = cases['f16'][1],cases[name][1]
        summary['security']['f16_'+name] = parser.security_diff(baseline['first'],candidate['first'],1024)
        pairs = {}
        for role in (0,1):
            a = [r for r in baseline['records'][:48] if r['role'] == role]
            b = [r for r in candidate['records'][:48] if r['role'] == role]
            av, bv = [parser.parse_schema(fdec,r) for r in a], [parser.parse_schema(fdec,r) for r in b]
            pairs[str(role)] = {'paired':len(a),
                'paired_valid':sum(x[0] == y[0] == 'valid' for x,y in zip(av,bv)),
                'paired_valid_raw_equal':sum(x[0] == y[0] == 'valid' and ar['raw'] == br['raw'] for x,y,ar,br in zip(av,bv,a,b)),
                'paired_valid_schema_equal':sum(x[0] == y[0] == 'valid' and x[1] == y[1] for x,y in zip(av,bv))}
        summary['paired'][name] = pairs
    return summary


def main():
    os.umask(0o077); resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    if os.geteuid() != 0 or sys.version_info[:2] != (3,13) or sys.argv[1:]:
        raise RuntimeError('invalid aggregate invocation')
    group = common.isolation('fdec287-aggregate-v1')
    parser = common.module('fdec283_aggregate',common.LEGACY/'aggregate.py',OLD_AGG_SHA)
    legacy = common.module('fdec283_case',common.LEGACY/'run_case.py',LEGACY_SHA)
    runner = common.module('fdec287_case',ROOT/'run_case.py',RUNNER_SHA)
    fdec, parser_identity = secure_parser()
    matrix_path = ROOT/'matrix-v1.json'; common.private(matrix_path)
    matrix = json.loads(matrix_path.read_bytes())
    expected_modes = ['tech-f16-v2','tech-q8-v2','tech-q4-v2','f16','q8','q4']
    if (matrix.get('phase') != 'complete' or matrix.get('real_mail') is not False
            or matrix.get('runner_sha256') != RUNNER_SHA or matrix.get('controller_sha256') != CONTROLLER_SHA
            or [entry.get('mode') for entry in matrix.get('cases',[])] != expected_modes):
        raise RuntimeError('matrix incomplete or unbound')
    selected, _, _, corpus_sha = legacy.inputs()
    variants = runner.base_variants(selected)
    runner.verify_technical_gate(corpus_sha)
    cases = {}
    for control in matrix['cases']:
        name = control['mode']; report, data, proof = ROOT/(name+'.json'), ROOT/(name+'.bin'), ROOT/(name+'-terminal.json')
        for path in (report,data,proof): common.private(path)
        terminal = json.loads(proof.read_bytes()); record = json.loads(report.read_bytes())
        unit = 'fdec287-case-v1-'+name
        quiet_unit(unit)
        status = terminal.get('status',{})
        if (control.get('phase') != 'complete' or control.get('unit') != unit
                or control.get('terminal_sha256') != common.sha(proof) or terminal.get('phase') != 'complete'
                or terminal.get('unit') != unit or terminal.get('controller_sha256') != CONTROLLER_SHA
                or terminal.get('runner_sha256') != RUNNER_SHA or terminal.get('report_sha256') != common.sha(report)
                or terminal.get('output_sha256') != common.sha(data)
                or tuple(status.get(k) for k in ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus'))
                   != ('loaded','active','exited','success','1','0')
                or status.get('ControlGroup') not in ('','/system.slice/'+unit+'.service')):
            raise RuntimeError('terminal proof mismatch')
        if (record.get('phase') != 'complete' or record.get('mode') != name or record.get('real_mail') is not False
                or record.get('production_guard_executed') is not False or record.get('adapter_effect_checked') is not True
                or record.get('unit') != unit or record.get('runner_sha256') != RUNNER_SHA
                or record.get('probe_sha256') != runner.PROBE_BINARY_SHA
                or record.get('corpus_sha256') != corpus_sha or record.get('output_sha256') != common.sha(data)):
            raise RuntimeError('case report mismatch')
        events = record.get('memory_events',{})
        if any(events.get(k,-1) != 0 for k in ('oom','oom_kill','max')) or record.get('cgroup_peak_bytes',0) <= 0 or record.get('process_peak_rss_bytes',0) <= 0:
            raise RuntimeError('resource evidence unavailable')
        if name in ('f16','q8','q4'):
            expected = [variants[name],selected['adapter833'],selected['adapter1234']]
            if (record.get('inputs') != [{'sha256':item[1],'size':item[2]} for item in expected]
                    or record.get('model_bytes') != expected[0][2]
                    or record.get('model_and_adapter_bytes') != sum(item[2] for item in expected)):
                raise RuntimeError('model identity mismatch')
            cases[name] = (record,parser.parse_binary(data.read_bytes()))
    summary = summarize(cases, parser, fdec)
    after, _, _, corpus_after = legacy.inputs()
    if after != selected or runner.base_variants(after) != variants or corpus_after != corpus_sha:
        raise RuntimeError('aggregate inputs changed')
    _, parser_after = secure_parser()
    if parser_after != parser_identity:
        raise RuntimeError('private parser changed during aggregation')
    for name in expected_modes:
        quiet_unit('fdec287-case-v1-'+name)
    events = {k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
    if any(events.get(k,-1) != 0 for k in ('oom','oom_kill','max')):
        raise RuntimeError('aggregate resource failure')
    common.save(ROOT/'aggregate-v1.json',summary)
    print('Private aggregate verified and saved.')


if __name__ == '__main__':
    main()
