#!/usr/bin/env python3
"""One CPU startup measurement using only the established random GGUF fixture."""
import hashlib
import json
import os
import resource
import sys
from pathlib import Path
import fdemailclassifier as fdec

ROOT = Path('/root/fdec026-observed-native-fixture-20261204')
PROFILES = {'one': ('provider_833',),
            'two': ('provider_833', 'provider_1234'),
            'three': ('provider_833', 'provider_1234', 'base_encoder')}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in PROFILES:
        raise RuntimeError('invalid synthetic profile')
    roles = PROFILES[sys.argv[1]]
    line = Path('/proc/self/cgroup').read_text(encoding='ascii').strip()
    if not line.startswith('0::/system.slice/fdec276-memory-'):
        raise RuntimeError('unexpected cgroup')
    group = Path('/sys/fs/cgroup') / line[4:]
    if int((group / 'memory.max').read_text()) != 1024**3 or int((group / 'memory.swap.max').read_text()) != 0:
        raise RuntimeError('resource limits missing')
    read = lambda name: (ROOT / name).read_bytes()
    manifest, description, status = read('manifest.bin'), read('description.bin'), read('status-5.bin')
    signed = {'issuer_public_key': read('issuer.bin'), 'grant': read('grant-a.bin'),
              'grant_signature': read('grant-a.sig'), 'status': status,
              'status_signature': read('status-5.sig'), 'manifest_sha256': sha(manifest),
              'description_sha256': sha(description), 'installation_sha256': 'd' * 64,
              'status_sha256': sha(status), 'minimum_status_revision': 5,
              'now_utc_seconds': 150, 'maximum_status_age_seconds': 60,
              'maximum_grant_lifetime_seconds': 100}
    candidate = fdec.prepare_candidate(str(ROOT), 15_677_536, 15_676_512 * 8,
                                       manifest, sha(manifest), description, 'und', signed,
                                       shared_model_snapshots=True, model_roles=roles)
    candidate_bytes = candidate.snapshot_budget()[0]
    candidate_current = int((group / 'memory.current').read_text())
    bundle = candidate.prepare_native(signed, model_roles=roles)
    runtime = bundle.start_host_controlled(signed, startup_timeout_seconds=300, model_roles=roles)
    try:
        events = {key: int(value) for key, value in
                  (line.split() for line in (group / 'memory.events').read_text().splitlines())}
        if any(events.get(key, -1) != 0 for key in ('max', 'oom', 'oom_kill')):
            raise RuntimeError('memory limit reached')
        print(json.dumps({'profile': sys.argv[1], 'role_count': len(roles),
                          'candidate_snapshot_bytes': candidate_bytes,
                          'candidate_cgroup_current_bytes': candidate_current,
                          'startup_cgroup_current_bytes': int((group / 'memory.current').read_text()),
                          'startup_cgroup_peak_bytes': int((group / 'memory.peak').read_text()),
                          'process_peak_rss_kib': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                          'memory_events': events}, sort_keys=True))
    finally:
        runtime.close()


if __name__ == '__main__':
    main()
