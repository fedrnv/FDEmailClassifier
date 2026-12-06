#!/usr/bin/env python3
"""Compare protected invented profile outputs; publish grouped counts only."""
import hashlib
import errno
import json
import math
import os
import socket
import stat
import sys
import types
from collections import Counter
from pathlib import Path

OLD = Path('/root/fdec294-q8-worker-20261206')
OUT = Path('/root/fdec303-profile-compare-20261206')
PARSER = Path('/root/fdec302-selected-adaptive-20261206/strict-parser')
HEADS = ('spam', 'phishing', 'malware')
STATES = ('clear', 'flagged', 'unknown')
OBSERVED = {}


def read(path):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077
            or info.st_nlink != 1 or path.resolve(strict=True) != path):
        raise RuntimeError('invalid protected input')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        opened = os.fstat(file.fileno())
        if (opened.st_dev, opened.st_ino, opened.st_size, opened.st_nlink) != (info.st_dev, info.st_ino, info.st_size, 1):
            raise RuntimeError('protected input changed')
        data = file.read()
        after = os.fstat(file.fileno())
        if (after.st_dev, after.st_ino, after.st_size, after.st_nlink) != (opened.st_dev, opened.st_ino, opened.st_size, 1):
            raise RuntimeError('protected input changed during read')
    digest = hashlib.sha256(data).hexdigest()
    if path in OBSERVED and OBSERVED[path] != digest:
        raise RuntimeError('protected input changed between checks')
    OBSERVED[path] = digest
    return data


def load(path):
    return json.loads(read(path))


def compare(profiles):
    """Account for every paired record; no example or model content returned."""
    if set(profiles) != set(range(1, 8)) or any(set(p) != set(range(24)) for p in profiles.values()):
        raise ValueError('incomplete profile pairing')
    full = profiles[7]
    output = {}
    for mask in range(1, 7):
        sample = profiles[mask]
        pairs = [(full[i], sample[i]) for i in range(24)]
        equal = {'whole':sum(a == b for a,b in pairs),
                 'topics_set':sum(set(a['topics']) == set(b['topics']) for a,b in pairs),
                 'topics_wire':sum(a['topics'] == b['topics'] for a,b in pairs)}
        for field in ('status', 'priority', 'suggested_action'):
            equal[field] = sum(a[field] == b[field] for a,b in pairs)
        heads = {}
        for head in HEADS:
            transitions = Counter()
            wire = Counter()
            for a,b in pairs:
                left, right = a['security'][head], b['security'][head]
                if left not in STATES or right not in STATES:
                    raise ValueError('unexpected security state')
                wire[right] += 1
                transitions[(left, right)] += 1
            heads[head] = {'profile_wire_counts':{state:wire[state] for state in STATES},
                'availability':'unsupported' if head == 'malware' else 'enabled' if mask & 4 else 'omitted',
                'full_to_profile':{left+' -> '+right:transitions[left,right] for left in STATES for right in STATES}}
        output[str(mask)] = {'paired':len(pairs), 'unpaired':0,
            'general_roles':int(bool(mask & 1))+int(bool(mask & 2)),
            'security_role_enabled':bool(mask & 4), 'equal':equal, 'security':heads}
    return output


def validate_observations(observations, mask, rows, parse_result):
    mode = 'profile-'+str(mask)
    if (len(observations) != 26 or observations[0].get('kind') != 'start'
            or observations[0].get('mask') != mask or observations[0].get('mode') != mode
            or observations[0].get('context') != 2048 or observations[0].get('threads') != 2
            or observations[0].get('test_authority') is not True or observations[0].get('stub') is not False
            or observations[-1] != {'kind':'complete','requests':24,'snapshot_released':True}):
        raise RuntimeError('profile incomplete')
    current = {}; timings = []
    for i,record in enumerate(observations[1:-1]):
        result = record.get('result')
        if (record.get('kind') != 'request' or record.get('index') != i or record.get('group') != rows[i]['group']
                or record.get('outcome') != 'schema_valid' or not isinstance(result,dict)
                or record.get('native_decode_calls') != bool(mask & 1)+bool(mask & 2)
                or parse_result(json.dumps(result,separators=(',',':'))) != result):
            raise RuntimeError('profile observation invalid')
        security = result['security']
        if (security['malware'] != 'unknown' or (not mask & 4 and
                (security['spam'] != 'unknown' or security['phishing'] != 'unknown'))):
            raise RuntimeError('security role boundary invalid')
        current[i] = result
        seconds = record.get('seconds')
        if isinstance(seconds,bool) or not isinstance(seconds,(int,float)) or not math.isfinite(seconds) or seconds < 0:
            raise RuntimeError('invalid case timing')
        timings.append(seconds)
    return current, timings


def isolation():
    if os.geteuid() != 0 or sys.argv[1:]:
        raise RuntimeError('invalid recount request')
    line = Path('/proc/self/cgroup').read_text().strip()
    if line != '0::/system.slice/fdec303-compare.service':
        raise RuntimeError('unexpected unit')
    group = Path('/sys/fs/cgroup') / line[4:]
    if (int((group/'memory.max').read_text()) > 9*1024**3 or int((group/'memory.swap.max').read_text()) != 0
            or int((group/'pids.max').read_text()) > 128):
        raise RuntimeError('resource limits missing')
    quota, period = map(int,(group/'cpu.max').read_text().split())
    if quota > period*2 or os.stat('/proc/self/ns/net').st_ino == os.stat('/proc/1/ns/net').st_ino:
        raise RuntimeError('CPU or network isolation missing')
    for family in (socket.AF_INET, socket.AF_INET6, socket.AF_UNIX, socket.AF_NETLINK, socket.AF_PACKET):
        for kind in (socket.SOCK_STREAM,socket.SOCK_DGRAM):
            try:
                sock = socket.socket(family, kind)
            except OSError as error:
                if error.errno not in (errno.EPERM,errno.EACCES,errno.EAFNOSUPPORT):
                    raise
                continue
            sock.close()
            raise RuntimeError('unexpected socket access')
    for fd in Path('/proc/self/fd').iterdir():
        try:
            if stat.S_ISSOCK(fd.stat().st_mode):
                raise RuntimeError('inherited socket')
        except FileNotFoundError:
            pass
    for path in (Path('/root'), OLD, OUT, PARSER, PARSER/'fdemailclassifier'):
        info = path.lstat()
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077
                or path.resolve(strict=True) != path):
            raise RuntimeError('protected directory invalid')
    return group


def assert_case_inactive(mode):
    if os.path.lexists(OLD/(mode+'-start-uncertain.json')):
        raise RuntimeError('unreconciled case')
    group = Path('/sys/fs/cgroup/system.slice')/('fdec294-case-'+mode+'.service')
    if group.exists() and dict(line.split() for line in (group/'cgroup.events').read_text().splitlines()).get('populated') != '0':
        raise RuntimeError('prior case still running')


def main():
    os.umask(0o077)
    group = isolation()
    prepare_path = OLD/'prepare.py'
    data = read(prepare_path)
    if hashlib.sha256(data).hexdigest() != '71227502bf7fcaec8501a3e9731f452bc069726125cda969e76af6543b47c0d6':
        raise RuntimeError('prior verifier identity mismatch')
    prepare = types.ModuleType('fdec303_prior'); prepare.__file__ = str(prepare_path)
    exec(compile(data, str(prepare_path), 'exec'), prepare.__dict__)
    before = prepare.verify()
    corpus = load(OLD/'corpus.json')
    rows = corpus['rows']
    if (corpus.get('schema') != 'fdec-artificial-safety-smoke/v1' or corpus.get('source') != 'newly_invented'
            or len(rows) != 24 or [r.get('index') for r in rows] != list(range(24))
            or any(sum(r.get('group') == g for r in rows) != 8 for g in ('ordinary','spam','phishing'))):
        raise RuntimeError('invalid invented corpus')
    wrapper = PARSER/'fdemailclassifier/__init__.py'; native = PARSER/'fdemailclassifier/_native.so'
    if (hashlib.sha256(read(wrapper)).hexdigest() != '051668acdd1adfc14fe1ea0fa9159d7f914fa9a11bbf8f9f7c42fbe061d94b9a'
            or hashlib.sha256(read(native)).hexdigest() != '142f60f9cda494ea162a4999709e5f6e97481bee69a62ed024ccb21e3a7f34a9'):
        raise RuntimeError('strict parser identity mismatch')
    sys.path.insert(0,str(PARSER))
    import fdemailclassifier as fdec
    if Path(fdec.__file__).resolve() != wrapper or Path(fdec._native.__file__).resolve() != native:
        raise RuntimeError('unexpected parser')
    build_path = OLD/'build-attestation.json'; build = load(build_path)
    build_sha = hashlib.sha256(read(build_path)).hexdigest()
    if (build.get('schema') != 'fdec294-build/v1' or build.get('phase') != 'complete'
            or build.get('source_revision') != '94d0506' or build.get('test_only') is not True
            or build.get('inputs') != before or set(build.get('builds', {})) != {'default', 'private'}):
        raise RuntimeError('build evidence invalid')
    for name in ('default', 'private'):
        entry = build['builds'][name]
        if (hashlib.sha256(read(Path(entry['binary']))).hexdigest() != entry['sha256']
                or hashlib.sha256(read(OLD/(name+'-build.log'))).hexdigest() != entry['log_sha256']):
            raise RuntimeError('build changed')
    runner = read(OLD/'run_case.py')
    if hashlib.sha256(runner.replace(b'\r\n',b'\n')).hexdigest() != '774067e5885bc730660624fea58f89480ab9f5cca93a3478f6112280ca02b79d':
        raise RuntimeError('case runner source changed')
    runner_sha = hashlib.sha256(runner).hexdigest()
    historical = load(OLD/'aggregate-v1.json')
    if historical.get('schema') != 'fdec294-aggregate/v1':
        raise RuntimeError('missing accepted profile summary')
    profiles = {}; resources = {}
    for mask in range(1,8):
        mode = 'profile-'+str(mask)
        case_path = OLD/(mode+'-case.json'); case_data = read(case_path); case = json.loads(case_data)
        terminal = load(OLD/(mode+'-terminal.json')); output_data = read(OLD/(mode+'.jsonl'))
        if (case.get('schema') != 'fdec294-case/v1' or case.get('phase') != 'complete'
                or case.get('mode') != mode or case.get('mask') != mask or case.get('test_only') is not True
                or case.get('real_mail') is not False or case.get('inputs') != before
                or case.get('binary_sha256') != build['builds']['private']['sha256']
                or case.get('build_attestation_sha256') != build_sha
                or case.get('output_sha256') != hashlib.sha256(output_data).hexdigest()
                or terminal.get('schema') != 'fdec294-terminal/v1' or terminal.get('phase') != 'complete'
                or terminal.get('unit') != 'fdec294-case-'+mode
                or terminal.get('case_sha256') != hashlib.sha256(case_data).hexdigest()
                or terminal.get('output_sha256') != case['output_sha256']
                or terminal.get('runner_sha256') != runner_sha or terminal.get('build_attestation_sha256') != build_sha):
            raise RuntimeError('case binding mismatch')
        if tuple(terminal['state'].get(k) for k in ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus')) != ('loaded','active','exited','success','1','0'):
            raise RuntimeError('case did not complete')
        unit_group = '/system.slice/fdec294-case-'+mode+'.service'
        if terminal['state'].get('ControlGroup') not in ('',unit_group):
            raise RuntimeError('unreconciled case')
        assert_case_inactive(mode)
        for suffix,key in (('-stdout.log','stdout_sha256'),('-stderr.log','stderr_sha256')):
            if hashlib.sha256(read(OLD/(mode+suffix))).hexdigest() != case.get(key):
                raise RuntimeError('case log changed')
        if any(case['memory_events'].get(k) != 0 for k in ('max','oom','oom_kill')):
            raise RuntimeError('case memory event')
        observations = [json.loads(line) for line in output_data.splitlines()]
        current, timings = validate_observations(observations,mask,rows,fdec.parse_result)
        prior = historical['profiles'][str(mask)]
        import statistics
        if (prior['schema_valid'] != 24 or prior['errors'] != 0 or prior['unrun'] != 0
                or prior['process_peak_rss_bytes'] != case['process_peak_rss_bytes']
                or prior['unit_cgroup_peak_bytes'] != case['cgroup_peak_bytes']
                or prior['snapshot_bytes'] != observations[0]['snapshot_bytes']
                or prior['preparation_seconds'] != observations[0]['preparation_seconds']
                or prior['startup_seconds'] != observations[0]['startup_seconds']
                or prior['elapsed_seconds'] != case['elapsed_seconds']
                or prior['median_schema_valid_seconds'] != round(statistics.median(timings),3)
                or prior['median_all_attempts_seconds'] != round(statistics.median(timings),3)):
            raise RuntimeError('historical resource summary mismatch')
        profiles[mask] = current
        resources[str(mask)] = {k:prior[k] for k in ('process_peak_rss_bytes','unit_cgroup_peak_bytes',
            'median_schema_valid_seconds','preparation_seconds','startup_seconds','snapshot_bytes')}
    result = {'schema':'fdec303-profile-comparison/v1', 'phase':'complete', 'pairs':compare(profiles),
              'resources':resources, 'scope':'retained invented cases; no model executed'}
    if prepare.verify() != before:
        raise RuntimeError('prior protected inputs changed')
    for path in list(OBSERVED):
        read(path)
    for mask in range(1,8):
        assert_case_inactive('profile-'+str(mask))
    if any(int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines()) if k in ('max','oom','oom_kill')):
        raise RuntimeError('recount resource limit event')
    fd = os.open(OUT/'aggregate.json', os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd,'w',encoding='ascii') as file:
        json.dump(result,file,sort_keys=True,separators=(',',':')); file.flush(); os.fsync(file.fileno())


if __name__ == '__main__':
    main()
