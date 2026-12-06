#!/usr/bin/env python3
"""Display only aggregate, non-payload observations from the private report."""
import json
import os
import stat
from pathlib import Path

path = Path('/root/fdec297-microbatch-shared-20261206-v2/aggregate.json')
info = path.lstat()
if (os.geteuid() != 0 or not stat.S_ISREG(info.st_mode) or info.st_uid != 0
        or stat.S_IMODE(info.st_mode) & 0o077 or info.st_nlink != 1 or path.resolve(strict=True) != path):
    raise SystemExit('invalid private report')
report = json.loads(path.read_bytes())
if report.get('schema') != 'fdec297-aggregate/v1' or report.get('phase') != 'complete' or report.get('real_mail') is not False:
    raise SystemExit('invalid report scope')
allowed = ('valid','errors','unrun','short_valid','short_errors','short_unrun',
           'short_status_counts','short_security_by_intended_group',
           'median_short_seconds','long_seconds','preparation_seconds','startup_seconds',
           'snapshot_bytes','process_peak_rss_bytes','cgroup_peak_bytes','memory_events','decode_calls')
result = {mode:{key:report[mode][key] for key in allowed} for mode in ('baseline','small')}
result['comparison'] = report['comparison']
result['long_native'] = {}
for mode in ('baseline','small'):
    result['long_native'][mode] = {}
    for role, entry in report['native_long'][mode].items():
        start = entry['start']
        result['long_native'][mode][role] = {
            'outcome':entry['outcome'], 'ubatch':start.get('ubatch'),
            'causal':start.get('causal'), 'over_512':start.get('tokens',0)>512,
            'split_eligible':entry['split_eligible']}
print(json.dumps(result,sort_keys=True))
