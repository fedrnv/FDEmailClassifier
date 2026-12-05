#!/usr/bin/env python3
"""Independently validate and summarize paired startup-only observations."""
import json
import math
from pathlib import Path

ROOT = Path('/root/fdec277-profile-v2-20261205')
DATA = Path('/root/fdec272-release-20261205')
NAMES = ('provider_833', 'provider_1234', 'base_encoder')
PATH_ROLES = {'providers/833_step650/classifier-f16.gguf': NAMES[0],
              'providers/1234_step960/classifier-f16.gguf': NAMES[1],
              'base/base-f16.gguf': NAMES[2]}
ORDER = (7, 1, 2, 4, 3, 5, 6)


def expected_budget(name, roles):
    manifest = json.loads((DATA / ('cache-' + name) / 'manifest.bin').read_bytes())
    total = 0
    for entry in manifest['files']:
        role = PATH_ROLES.get(entry['path'])
        if entry['path'] != 'classifier.json' and (role is None or role in roles):
            total += entry['size']
            # The selected manifest binds the runtime contract to both providers.
            if entry['path'] == 'runtime-contract.json':
                total += entry['size']
    return total


def main():
    summary = json.loads((ROOT / 'measurement-progress.json').read_bytes())
    if summary.get('phase') != 'complete' or summary.get('test_authority') is not True:
        raise RuntimeError('measurement incomplete')
    if summary.get('real_mail') is not False or summary.get('classification_attempted') is not False:
        raise RuntimeError('unexpected measurement scope')
    cases = summary.get('cases')
    if not isinstance(cases, list) or len(cases) != 42:
        raise RuntimeError('incomplete case matrix')
    order = [(name, mask, mode) for name in ('Q4', 'Q8', 'F16') for mask in ORDER
             for mode in ('full', 'profiled')]
    result = {}
    for (name, mask, mode), controller in zip(order, cases, strict=True):
        if (controller.get('format'), controller.get('mask'), controller.get('mode')) != (name, mask, mode):
            raise RuntimeError('case ordering or identity mismatch')
        disk = json.loads((ROOT / 'cases' / f'{name}-{mask}-{mode}.json').read_bytes())
        expected = dict(controller)
        if expected.pop('unit_exit', None) != 0 or disk != expected:
            raise RuntimeError('controller and worker disagree')
        roles = [role for i, role in enumerate(NAMES) if mask & (1 << i)]
        if disk.get('phase') != 'complete' or disk.get('roles') != roles or disk.get('mode') != mode:
            raise RuntimeError('case profile mismatch')
        if disk.get('real_mail') is not False or disk.get('classification_attempted') is not False:
            raise RuntimeError('case scope mismatch')
        if disk.get('test_authority') is not True or disk.get('close_failed'):
            raise RuntimeError('case authority or shutdown mismatch')
        wanted_roles = NAMES if mode == 'full' else roles
        budget = disk.get('candidate_budget_bytes')
        if budget != expected_budget(name, wanted_roles) or disk.get('native_budget_bytes') != budget:
            raise RuntimeError('snapshot accounting mismatch')
        events = disk.get('memory_events', {})
        if any(events.get(key, -1) != 0 for key in ('oom', 'oom_kill', 'max')):
            raise RuntimeError('case encountered memory limit')
        for key in ('candidate_seconds', 'native_preparation_seconds', 'runtime_start_seconds'):
            value = disk.get(key)
            if not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise RuntimeError('invalid timing')
        for key in ('process_peak_rss_bytes', 'cgroup_peak_bytes', 'candidate_cgroup_current_bytes'):
            if not isinstance(disk.get(key), int) or disk[key] <= 0:
                raise RuntimeError('invalid memory metric')
        result[name, mask, mode] = disk
    output = ['| Format | Roles | Snapshot full / selected, MiB | Cgroup peak full / selected, MiB | RSS peak full / selected, MiB | Candidate full / selected, s | Startup full / selected, s |',
              '| --- | --- | ---: | ---: | ---: | ---: | ---: |']
    for name in ('F16', 'Q8', 'Q4'):
        for mask in ORDER:
            a, b = result[name, mask, 'full'], result[name, mask, 'profiled']
            roles = '+'.join(('833' if x == NAMES[0] else '1234' if x == NAMES[1] else 'encoder') for x in b['roles'])
            pairs = []
            for key in ('candidate_budget_bytes', 'cgroup_peak_bytes', 'process_peak_rss_bytes'):
                pairs.append(f"{a[key] / 1024**2:.1f} / {b[key] / 1024**2:.1f}")
            pairs.extend(f"{a[key]:.3f} / {b[key]:.3f}" for key in ('candidate_seconds', 'runtime_start_seconds'))
            output.append(f"| {name} | {roles} | " + ' | '.join(pairs) + ' |')
    target = ROOT / 'aggregate-v2.md'
    with target.open('x', encoding='utf-8') as out:
        out.write('\n'.join(output) + '\n')
    print('Validated all 42 worker/controller records, role budgets and memory events.')


if __name__ == '__main__':
    main()
