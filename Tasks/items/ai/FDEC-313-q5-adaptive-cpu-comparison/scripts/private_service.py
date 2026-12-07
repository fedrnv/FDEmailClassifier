#!/usr/bin/env python3
"""Wait for live unit attestation before touching private task inputs."""
import json
import os
import signal
import sys
from pathlib import Path
import private_prepare
import private_build
import private_records
import protected_inputs
import stage_gate

ROOT = Path('/root/fdec313-q5-adaptive-v2-20261207')
UNITS = {'synthetic': 'fdec313-launcher-preflight-v4',
         'private': 'fdec313-private-prepare-v1', 'build': 'fdec313-private-build-v1'}


def perform(mode, nonce, manifest):
    if mode not in UNITS:
        raise ValueError('invalid stage mode')
    unit = UNITS[mode]
    private_prepare.private_directory(Path('/root'))
    private_prepare.private_directory(ROOT)
    private_prepare.check_isolation(unit)
    gate_path = ROOT / (unit + '-gate.json')
    invocation = stage_gate.wait(lambda: protected_inputs.read_private(gate_path), unit,
                                 os.getpid(), nonce, manifest, 45)
    if mode == 'build':
        build_sha = private_build.main(nonce, manifest, invocation)
        build_data = protected_inputs.read_private(private_build.WORK / 'build.json')
        import hashlib
        if hashlib.sha256(build_data).hexdigest() != build_sha:
            raise RuntimeError('private build proof changed')
        result = {'schema': 'fdec313-private-build-completion/v1', 'phase': 'complete',
                  'unit': unit, 'pid': os.getpid(), 'nonce': nonce, 'manifest': manifest,
                  'invocation': invocation, 'build_sha256': build_sha}
        private_prepare.save(private_build.WORK / 'stage-completion.json',
                             json.dumps(result, sort_keys=True, separators=(',', ':')).encode('ascii'))
        private_prepare.sync_directory(private_build.WORK)
        return
    if mode == 'private':
        private_prepare.main(nonce, manifest)  # Requires the process-bound live gate again.
        preparation = protected_inputs.read_private(private_prepare.DESTINATION / 'preparation.json')
        guard = protected_inputs.read_private(private_prepare.DESTINATION / 'guard-list.txt')
        corpus = protected_inputs.read_private(private_prepare.DESTINATION / 'corpus.json')
        state = protected_inputs.verify()
        expected_guard = private_prepare.expected_guard()
        preparation_sha = private_records.verify_preparation(preparation, guard, corpus, state, expected_guard)
        if protected_inputs.verify() != state:
            raise RuntimeError('private source changed before receipt')
        if (protected_inputs.read_private(private_prepare.DESTINATION / 'preparation.json') != preparation
                or protected_inputs.read_private(private_prepare.DESTINATION / 'guard-list.txt') != guard
                or protected_inputs.read_private(private_prepare.DESTINATION / 'corpus.json') != corpus):
            raise RuntimeError('private preparation changed before receipt')
        result = {'schema': 'fdec313-private-stage-completion/v1', 'phase': 'complete',
                  'unit': unit, 'pid': os.getpid(), 'nonce': nonce, 'manifest': manifest,
                  'invocation': invocation, 'preparation_sha256': preparation_sha}
        private_prepare.save(private_prepare.DESTINATION / 'stage-completion.json',
                             json.dumps(result, sort_keys=True, separators=(',', ':')).encode('ascii'))
        private_prepare.sync_directory(private_prepare.DESTINATION)
        return
    result = {'schema': 'fdec313-launcher-probe/v1', 'phase': 'complete',
              'unit': unit, 'pid': os.getpid(), 'nonce': nonce,
              'manifest': manifest, 'invocation': invocation}
    private_prepare.save(ROOT / 'launcher-synthetic-v4.json',
                         json.dumps(result, sort_keys=True, separators=(',', ':')).encode('ascii'))


def main():
    if len(sys.argv) != 4:
        raise ValueError('invalid stage request')
    def expired(_signum, _frame):
        raise TimeoutError('stage deadline expired')
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(5400 if sys.argv[1] == 'build' else 1800)
    try:
        perform(*sys.argv[1:])
    finally:
        signal.alarm(0)


if __name__ == '__main__':
    raise SystemExit(private_prepare.run_sanitized(main))
