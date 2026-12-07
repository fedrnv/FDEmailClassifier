#!/usr/bin/env python3
"""Run one attested private case, or the launcher's synthetic control."""
import hashlib
import json
import os
import signal
import sys
import case_runner
import private_prepare
import protected_inputs
import stage_gate

ROOT = case_runner.ROOT
SYNTHETIC = 'fdec313-case-preflight-v1'


def perform(mode, nonce, manifest):
    unit = SYNTHETIC if mode == 'synthetic' else case_runner.unit(mode)
    private_prepare.private_directory(ROOT)
    private_prepare.check_isolation(unit)
    gate_path = ROOT / (unit + '-gate.json')
    invocation = stage_gate.wait(lambda: protected_inputs.read_private(gate_path), unit,
                                 os.getpid(), nonce, manifest, 45)
    if mode == 'synthetic':
        result = {'schema': 'fdec313-launcher-probe/v1', 'phase': 'complete',
                  'unit': unit, 'pid': os.getpid(), 'nonce': nonce,
                  'manifest': manifest, 'invocation': invocation}
        path = ROOT / 'case-synthetic-v1.json'
    else:
        case_sha = case_runner.main(mode, nonce, manifest, invocation)
        path = ROOT / ('case-' + mode + '-v1') / 'stage-completion.json'
        data = protected_inputs.read_private(path.parent / 'case.json')
        if hashlib.sha256(data).hexdigest() != case_sha:
            raise RuntimeError('case proof changed')
        result = {'schema': 'fdec313-case-completion/v1', 'phase': 'accounted',
                  'unit': unit, 'pid': os.getpid(), 'nonce': nonce,
                  'manifest': manifest, 'invocation': invocation, 'case_sha256': case_sha}
    private_prepare.save(path, json.dumps(result, sort_keys=True, separators=(',', ':')).encode('ascii'))
    private_prepare.sync_directory(path.parent)


def main():
    if len(sys.argv) != 4:
        raise ValueError('invalid case request')
    def expired(_signum, _frame):
        raise TimeoutError('case deadline expired')
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(10800 if sys.argv[1] in ('small', 'large') else 5400 if sys.argv[1] != 'synthetic' else 1800)
    try:
        perform(*sys.argv[1:])
    finally:
        signal.alarm(0)


if __name__ == '__main__':
    raise SystemExit(private_prepare.run_sanitized(main))
