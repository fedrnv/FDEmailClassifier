#!/usr/bin/env python3
"""Private selected-model Python probe; all message text remains on the VPS."""
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path('/root/fdec315-selected-q5-python-20261207')
CODE = ROOT / 'case-code-v1'
SELECTED = Path('/root/fdec295-q5-worker-20261206/selected')
CORPUS = Path('/root/fdec313-q5-adaptive-v2-20261207/private-prepared-v1/corpus.json')
ROLES = ('provider_833', 'provider_1234', 'base_encoder')


def load_corpus(data):
    value = json.loads(data)
    rows = value.get('rows') if isinstance(value, dict) else None
    if (not isinstance(value, dict) or value.get('schema') != 'fdec-artificial-safety-smoke/v1' or value.get('source') != 'newly_invented'
            or not isinstance(rows, list) or len(rows) != 25
            or any(not isinstance(row, dict) or type(row.get('index')) is not int or row['index'] != index
                   or not isinstance(row.get('subject'), str) or not isinstance(row.get('body'), str)
                   for index, row in enumerate(rows))):
        raise ValueError('invalid invented corpus')
    return rows


def selected_roles(mask):
    if type(mask) is not int or not 1 <= mask <= 7:
        raise ValueError('invalid role mask')
    return tuple(role for index, role in enumerate(ROLES) if mask & (1 << index))


def cgroup_snapshot(unit):
    group = Path('/sys/fs/cgroup/system.slice') / (unit + '.service')
    events = {}
    for line in (group / 'memory.events').read_text(encoding='ascii').splitlines():
        key, value = line.split()
        if key in events or not value.isdecimal():
            raise RuntimeError('invalid cgroup events')
        events[key] = int(value)
    if any(key not in events for key in ('max', 'oom', 'oom_kill')):
        raise RuntimeError('missing cgroup event')
    pressure = {}
    for line in (group / 'memory.pressure').read_text(encoding='ascii').splitlines():
        fields = line.split()
        if fields[0] in pressure:
            raise RuntimeError('duplicate cgroup pressure')
        totals = [field[6:] for field in fields[1:] if field.startswith('total=')]
        if len(totals) != 1 or not totals[0].isdecimal():
            raise RuntimeError('invalid cgroup pressure')
        pressure[fields[0]] = int(totals[0])
    if not {'some', 'full'}.issubset(pressure):
        raise RuntimeError('missing cgroup pressure')
    return {'memory_peak_bytes': int((group / 'memory.peak').read_text(encoding='ascii')),
            'memory_events': events, 'memory_pressure_totals_us': pressure}


def main():
    import resource
    if os.geteuid() != 0 or len(sys.argv) != 2 or sys.argv[1] not in ('deny1', 'deny2', 'deny4', '1', '2', '3', '4', '5', '6', '7'):
        raise RuntimeError('invalid probe invocation')
    case = sys.argv[1]
    denial = case.startswith('deny')
    mask = int(case[4:]) if denial else int(case)
    environment = ROOT / ('diag-env-default-v1' if denial else 'diag-env-private-v1')
    work = ROOT / ('case-' + case + '-v1')
    if work.resolve(strict=True) != work or work.stat().st_uid != 0 or work.stat().st_mode & 0o077:
        raise RuntimeError('invalid private case directory')
    sys.path.insert(0, str(CODE))
    import guard_check
    import selected_fixture
    import verify_prior
    verify_prior.UNIT = 'fdec315-case-' + case + '-v1'
    verify_prior.check_isolation()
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
    rows = load_corpus(guard_check.private_read(CORPUS))

    path = work / 'records.jsonl'
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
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
                retry_context_tokens=2048, adaptive=True, threads=2, queue_capacity=1,
                request_timeout_seconds=300, startup_timeout_seconds=300) as classifier:
            append({'kind': 'start', 'mask': mask, 'case': case, 'expected': 1 if denial else 24,
                    'prepare_seconds': prepared - started, 'startup_seconds': time.monotonic() - prepared,
                    'test_authority': True})
            for index in range(1 if denial else 24):
                row = rows[index]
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
                        append({'kind': 'unrun', 'first_index': index + 1, 'count': 23 - index})
                        raise
                else:
                    if denial:
                        raise RuntimeError('ordinary wheel unexpectedly accepted selected tuple')
                    append({'kind': 'request', 'index': index, 'outcome': 'valid', 'result': result,
                            'seconds': time.monotonic() - tick,
                            'peak_rss_kib': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})
                finally:
                    os.write(2, f'FDEC315 input={index} event=end\n'.encode('ascii'))
        if prior.verify() != state:
            raise RuntimeError('selected inputs changed during case')
        append({'kind': 'resource', **cgroup_snapshot(verify_prior.UNIT)})
        append({'kind': 'complete', 'requests': 1 if denial else 24})


if __name__ == '__main__':
    main()
