#!/usr/bin/env python3
"""One-vCPU selected Q5 probe; private inputs and outputs stay on the VPS."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path('/root/fdec316-single-vcpu-q5-20261207')
ENV_ROOT = Path('/root/fdec315-selected-q5-python-20261207')
SELECTED = Path('/root/fdec295-q5-worker-20261206/selected')
CORPUS = Path('/root/fdec313-q5-adaptive-v2-20261207/private-prepared-v1/corpus.json')
ROLES = ('provider_833', 'provider_1234', 'base_encoder')
CASES = {'deny1': (1, 1, 0), 'short5': (5, 24, 0), 'short7': (7, 24, 0), 'long7': (7, 1, 24)}


def case_config(case):
    if not isinstance(case, str) or case not in CASES:
        raise ValueError('invalid case')
    return CASES[case]


def selected_roles(mask):
    if type(mask) is not int or not 1 <= mask <= 7:
        raise ValueError('invalid role mask')
    return tuple(role for index, role in enumerate(ROLES) if mask & (1 << index))


def load_corpus(data):
    value = json.loads(data)
    rows = value.get('rows') if isinstance(value, dict) else None
    if (not isinstance(value, dict) or value.get('schema') != 'fdec-artificial-safety-smoke/v1'
            or value.get('source') != 'newly_invented' or not isinstance(rows, list) or len(rows) != 25
            or any(not isinstance(row, dict) or type(row.get('index')) is not int or row['index'] != index
                   or not isinstance(row.get('subject'), str) or not isinstance(row.get('body'), str)
                   for index, row in enumerate(rows))):
        raise ValueError('invalid invented corpus')
    return rows


def bound_corpus(data, state):
    if (not isinstance(data, bytes) or not isinstance(state, dict)
            or state.get('corpus_sha256') != hashlib.sha256(data).hexdigest()):
        raise RuntimeError('invented corpus binding differs')
    return load_corpus(data)


def key_values(data):
    result = {}
    for line in data.splitlines():
        key, value = line.split()
        if key in result or not value.isdecimal():
            raise RuntimeError('invalid cgroup observation')
        result[key] = int(value)
    return result


def check_one_cpu_limits(group):
    if ((group / 'memory.max').read_text(encoding='ascii').strip() != str(3 * 1024**3)
            or (group / 'memory.swap.max').read_text(encoding='ascii').strip() != '0'):
        raise RuntimeError('unexpected memory limits')
    fields = (group / 'cpu.max').read_text(encoding='ascii').split()
    if (len(fields) != 2 or not all(value.isdecimal() for value in fields)
            or int(fields[0]) <= 0 or int(fields[1]) <= 0 or int(fields[0]) != int(fields[1])):
        raise RuntimeError('unexpected CPU quota')


def cgroup_snapshot(group):
    events = key_values((group / 'memory.events').read_text(encoding='ascii'))
    cpu = key_values((group / 'cpu.stat').read_text(encoding='ascii'))
    if not {'max', 'oom', 'oom_kill'}.issubset(events) or not {'usage_usec', 'user_usec', 'system_usec'}.issubset(cpu):
        raise RuntimeError('missing cgroup observation')
    pressure = {}
    for line in (group / 'memory.pressure').read_text(encoding='ascii').splitlines():
        fields = line.split()
        totals = [field[6:] for field in fields[1:] if field.startswith('total=')]
        if fields[0] in pressure or len(totals) != 1 or not totals[0].isdecimal():
            raise RuntimeError('invalid cgroup pressure')
        pressure[fields[0]] = int(totals[0])
    if not {'some', 'full'}.issubset(pressure):
        raise RuntimeError('missing cgroup pressure')
    return {'memory_peak_bytes': int((group / 'memory.peak').read_text(encoding='ascii')),
            'memory_events': events, 'memory_pressure_totals_us': pressure, 'cpu_totals_us': cpu}


def stage_snapshot(group):
    cpu = key_values((group / 'cpu.stat').read_text(encoding='ascii'))
    memory = key_values((group / 'memory.stat').read_text(encoding='ascii'))
    current = (group / 'memory.current').read_text(encoding='ascii').strip()
    if (not {'usage_usec', 'user_usec', 'system_usec'}.issubset(cpu)
            or not {'anon', 'file', 'shmem'}.issubset(memory) or not current.isdecimal()):
        raise RuntimeError('missing stage resource observation')
    return {'cpu_totals_us': cpu, 'memory_current_bytes': int(current),
            'memory_stat_bytes': {key: memory[key] for key in ('anon', 'file', 'shmem')}}


def cpu_delta(before, after):
    required = ('usage_usec', 'user_usec', 'system_usec')
    optional = ('nr_periods', 'nr_throttled', 'throttled_usec')
    if any((key in before) != (key in after) for key in optional):
        raise RuntimeError('CPU accounting fields changed')
    keys = required + tuple(key for key in optional if key in before)
    if any(type(before.get(key)) is not int or type(after.get(key)) is not int
           or before[key] < 0 or after[key] < before[key] for key in keys):
        raise RuntimeError('non-monotonic CPU accounting')
    return {key: after[key] - before[key] for key in keys}


def main():
    import resource
    if os.geteuid() != 0 or len(sys.argv) != 2:
        raise RuntimeError('invalid probe invocation')
    case = sys.argv[1]
    mask, expected, offset = case_config(case)
    denial = case == 'deny1'
    environment = ENV_ROOT / ('diag-env-default-v1' if denial else 'diag-env-private-v1')
    work = ROOT / ('case-' + case + '-v1')
    if work.resolve(strict=True) != work or work.stat().st_uid != 0 or work.stat().st_mode & 0o077:
        raise RuntimeError('invalid private case directory')
    import guard_check
    import selected_fixture
    import verify_prior
    verify_prior.UNIT = 'fdec316-case-' + case + '-v1'
    verify_prior.check_isolation()
    group = Path('/sys/fs/cgroup/system.slice') / (verify_prior.UNIT + '.service')
    check_one_cpu_limits(group)
    prior = verify_prior.load_prior()
    state = prior.verify()
    import fdemailclassifier as fdec
    from fdemailclassifier import _native
    if (not Path(fdec.__file__).resolve().is_relative_to(environment)
            or not Path(_native.__file__).resolve().is_relative_to(environment)):
        raise RuntimeError('unexpected installed wheel')
    manifest = guard_check.private_read(SELECTED / 'manifest.bin')
    description = guard_check.private_read(SELECTED / 'description.bin')
    metadata = json.loads(guard_check.private_read(SELECTED / 'metadata.json'))
    lineage = selected_fixture.lineage(manifest, metadata)
    original, derivative = selected_fixture.test_observations(manifest, lineage, description, str(work))
    corpus = guard_check.private_read(CORPUS)
    rows = bound_corpus(corpus, state)
    before_preparation = stage_snapshot(group)

    fd = os.open(work / 'records.jsonl', os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as output:
        def append(record):
            output.write(json.dumps(record, sort_keys=True, separators=(',', ':')) + '\n')
            output.flush()
            os.fsync(output.fileno())
        started = time.monotonic()
        candidate = fdec.prepare_quantized_candidate(
            str(SELECTED / 'cache'), 3 * 1024**3, 4 * 1024**3, manifest,
            selected_fixture.digest(manifest), description, 'und', original, derivative, lineage,
            model_roles=selected_roles(mask))
        prepared = time.monotonic()
        with fdec.QuantizedClassifier.from_candidate(candidate, context_tokens=1280,
                retry_context_tokens=2048, adaptive=True, threads=1, queue_capacity=1,
                request_timeout_seconds=300, startup_timeout_seconds=300) as classifier:
            append({'kind': 'start', 'mask': mask, 'case': case, 'expected': expected, 'threads': 1,
                    'prepare_seconds': prepared - started, 'startup_seconds': time.monotonic() - prepared,
                    'test_authority': True})
            before_requests = stage_snapshot(group)
            preparation_cpu = cpu_delta(before_preparation['cpu_totals_us'], before_requests['cpu_totals_us'])
            for index in range(expected):
                row = rows[offset + index]
                prepared_input = fdec.prepare_fields(row['subject'], row['body'])
                if (prepared_input.subject_truncated or prepared_input.body_truncated
                        or prepared_input.subject != row['subject'] or prepared_input.body != row['body']):
                    raise RuntimeError('invented input changed during preparation')
                tick = time.monotonic()
                os.write(2, f'FDEC315 input={index} event=begin\n'.encode('ascii'))
                try:
                    bound = classifier.submit(row['subject'], row['body'], attempts=1).result()
                    bound.recheck(classifier)
                    result = bound.classification()
                except fdec.ClassificationError:
                    append({'kind': 'request', 'index': index, 'outcome': 'rejected_unattributed' if denial else 'error',
                            'seconds': time.monotonic() - tick})
                    if not denial:
                        append({'kind': 'unrun', 'first_index': index + 1, 'count': expected - index - 1})
                        raise
                else:
                    if denial:
                        raise RuntimeError('ordinary wheel unexpectedly accepted selected tuple')
                    append({'kind': 'request', 'index': index, 'outcome': 'valid', 'result': result,
                            'seconds': time.monotonic() - tick,
                            'peak_rss_kib': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})
                finally:
                    os.write(2, f'FDEC315 input={index} event=end\n'.encode('ascii'))
            after_requests = stage_snapshot(group)
            request_cpu = cpu_delta(before_requests['cpu_totals_us'], after_requests['cpu_totals_us'])
        if prior.verify() != state or guard_check.private_read(CORPUS) != corpus:
            raise RuntimeError('selected inputs changed during case')
        check_one_cpu_limits(group)
        after_verification = stage_snapshot(group)
        cpu_delta(after_requests['cpu_totals_us'], after_verification['cpu_totals_us'])
        total = cgroup_snapshot(group)
        cpu_delta(after_verification['cpu_totals_us'], total['cpu_totals_us'])
        append({'kind': 'resource', **total, 'before_preparation': before_preparation,
                'before_requests': before_requests, 'after_requests': after_requests,
                'after_verification': after_verification, 'preparation_cpu_delta_us': preparation_cpu,
                'requests_cpu_delta_us': request_cpu})
        append({'kind': 'complete', 'requests': expected})


if __name__ == '__main__':
    main()
