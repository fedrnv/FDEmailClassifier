#!/usr/bin/env python3
"""Display only aggregate, non-payload observations from the private report."""
import json
import os
import stat
from pathlib import Path

path = Path('/root/fdec298-context-20261206-v3/aggregate.json')
info = path.lstat()
if (os.geteuid() != 0 or not stat.S_ISREG(info.st_mode) or info.st_uid != 0
        or stat.S_IMODE(info.st_mode) & 0o077 or info.st_nlink != 1 or path.resolve(strict=True) != path):
    raise SystemExit('invalid private report')
report = json.loads(path.read_bytes())
if report.get('schema') != 'fdec298-aggregate/v1' or report.get('phase') != 'complete' or report.get('real_mail') is not False:
    raise SystemExit('invalid report scope')
allowed = ('valid','errors','unrun','short_valid','short_errors','short_unrun',
           'short_status_counts','short_security_by_intended_group','short_route_counts',
           'short_security_route_counts','short_guard_overflows',
           'median_short_seconds','long_seconds','preparation_seconds','startup_seconds',
           'snapshot_bytes','process_peak_rss_bytes','cgroup_peak_bytes','memory_events','decode_calls')
result = {mode:{key:report[mode][key] for key in allowed} for mode in ('baseline','small')}
result['comparison'] = report['comparison']
result['prior_vs_fresh_baseline'] = report['prior_vs_fresh_baseline']
result['long_context'] = {}
for mode in ('baseline','small'):
    route = report['route_long_private'][mode]
    result['long_context'][mode] = {
        'worker_outcome':report[mode]['long_outcome'],
        'guard_overflow':any(g['role'] in (0,1) and g['general'] == 1 and g['call'] == 0
                             and g['tokens'] < 0 for g in route['guard']),
        'security_reached':route['security'] is not None,
        'provider_error':any(v['origin'] == 'Error' for v in route['general'].values()),
    }
print(json.dumps(result,sort_keys=True))
