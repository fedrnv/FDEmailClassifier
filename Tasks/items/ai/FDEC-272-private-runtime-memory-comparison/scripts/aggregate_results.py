#!/usr/bin/env python3
"""Independently verify and summarize bounded, startup-only case records."""
import json
import math
from pathlib import Path

ROOT = Path('/root/fdec272-release-20261205')
NAMES = ('provider_833', 'provider_1234', 'base_encoder')
ORDER = (7, 1, 2, 4, 3, 5, 6)


def main():
    summary = json.loads((ROOT / 'measurement-progress.json').read_bytes())
    if summary.get('phase') != 'complete' or summary.get('test_authority') is not True:
        raise RuntimeError('measurement incomplete')
    if summary.get('real_mail') is not False or summary.get('classification_attempted') is not False:
        raise RuntimeError('unexpected measurement scope')
    records = summary.get('cases')
    if not isinstance(records, list) or len(records) != 21:
        raise RuntimeError('incomplete case matrix')
    expected_order = [(name, mask) for name in ('Q4', 'Q8', 'F16') for mask in ORDER]
    rows = []
    budgets = {}
    for (name, mask), controller in zip(expected_order, records, strict=True):
        if controller.get('format') != name or controller.get('mask') != mask:
            raise RuntimeError('case ordering or identity mismatch')
        disk = json.loads((ROOT / 'cases' / f'{name}-{mask}.json').read_bytes())
        expected = dict(controller)
        if expected.pop('unit_exit', None) != 0 or disk != expected:
            raise RuntimeError('controller and worker disagree')
        roles = [role for i, role in enumerate(NAMES) if mask & (1 << i)]
        if disk.get('phase') != 'complete' or disk.get('roles') != roles:
            raise RuntimeError('case did not complete as expected')
        if disk.get('real_mail') is not False or disk.get('classification_attempted') is not False:
            raise RuntimeError('case scope mismatch')
        if disk.get('test_authority') is not True or disk.get('close_failed'):
            raise RuntimeError('case authority or shutdown mismatch')
        budget = disk.get('candidate_budget_bytes')
        if not isinstance(budget, int) or budget <= 0 or disk.get('native_budget_bytes') != budget:
            raise RuntimeError('snapshot budget mismatch')
        if name in budgets and budgets[name] != budget:
            raise RuntimeError('candidate budget varies by selected role')
        budgets[name] = budget
        events = disk.get('memory_events', {})
        if any(events.get(key, -1) != 0 for key in ('oom', 'oom_kill', 'max')):
            raise RuntimeError('case encountered memory limit')
        for key in ('candidate_seconds', 'native_preparation_seconds', 'runtime_start_seconds'):
            value = disk.get(key)
            if not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise RuntimeError('invalid timing')
        for key in ('process_peak_rss_bytes', 'cgroup_peak_bytes'):
            if not isinstance(disk.get(key), int) or disk[key] <= 0:
                raise RuntimeError('invalid memory metric')
        rows.append(disk)
    output = ['| Format | Roles | Candidate, s | Native preparation, s | Runtime start, s | Peak RSS, MiB | Cgroup peak, MiB |',
              '| --- | --- | ---: | ---: | ---: | ---: | ---: |']
    for row in rows:
        roles = '+'.join(('833' if x == 'provider_833' else '1234' if x == 'provider_1234' else 'encoder')
                         for x in row['roles'])
        output.append(f"| {row['format']} | {roles} | {row['candidate_seconds']:.3f} | "
                      f"{row['native_preparation_seconds']:.3f} | {row['runtime_start_seconds']:.3f} | "
                      f"{row['process_peak_rss_bytes'] / 1024**2:.1f} | {row['cgroup_peak_bytes'] / 1024**2:.1f} |")
    output.append('')
    output.append('Candidate snapshot budgets: ' + ', '.join(
        f'{name} {budgets[name] / 1024**2:.1f} MiB' for name in ('F16', 'Q8', 'Q4')) + '.')
    target = ROOT / 'aggregate-v1.md'
    with target.open('x', encoding='utf-8') as out:
        out.write('\n'.join(output) + '\n')
    print('Validated 21 private case records and wrote aggregate-v1.md.')


if __name__ == '__main__':
    main()
