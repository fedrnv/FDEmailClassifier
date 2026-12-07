#!/usr/bin/env python3
"""Wait for an attested gate, then run a synthetic probe or private recount."""
import hashlib
import json
import os
import signal
import sys
import private_prepare
import protected_inputs
import recount_driver
import stage_gate

ROOT = recount_driver.ROOT
UNITS = {'synthetic': 'fdec313-recount-preflight-v2', 'recount': recount_driver.UNIT}


def perform(mode, nonce, manifest):
    if mode not in UNITS:
        raise ValueError('invalid recount stage')
    unit = UNITS[mode]
    private_prepare.private_directory(ROOT)
    private_prepare.check_isolation(unit)
    gate_path = ROOT / (unit + '-gate.json')
    invocation = stage_gate.wait(lambda: protected_inputs.read_private(gate_path), unit,
                                 os.getpid(), nonce, manifest, 45)
    if mode == 'synthetic':
        result = {'schema': 'fdec313-launcher-probe/v1', 'phase': 'complete',
                  'unit': unit, 'pid': os.getpid(), 'nonce': nonce,
                  'manifest': manifest, 'invocation': invocation}
        path = ROOT / 'recount-synthetic-v2.json'
    else:
        digest = recount_driver.run(nonce, manifest)
        path = recount_driver.DESTINATION / 'stage-completion.json'
        if hashlib.sha256(protected_inputs.read_private(path.parent / 'recount.json')).hexdigest() != digest:
            raise RuntimeError('private recount changed')
        result = {'schema': 'fdec313-recount-completion/v1', 'phase': 'complete',
                  'unit': unit, 'pid': os.getpid(), 'nonce': nonce,
                  'manifest': manifest, 'invocation': invocation, 'recount_sha256': digest}
    private_prepare.save(path, json.dumps(result, sort_keys=True, separators=(',', ':')).encode('ascii'))
    private_prepare.sync_directory(path.parent)


def main():
    if len(sys.argv) != 4:
        raise ValueError('invalid recount request')
    def expired(_signum, _frame):
        raise TimeoutError('recount deadline expired')
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(5400 if sys.argv[1] == 'recount' else 1800)
    try:
        perform(*sys.argv[1:])
    finally:
        signal.alarm(0)


if __name__ == '__main__':
    raise SystemExit(private_prepare.run_sanitized(main))
