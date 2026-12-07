#!/usr/bin/env python3
"""Revalidate the prepared source and paired private build before a case."""
import hashlib
import json
import re
from pathlib import Path
import build_inputs
import build_terminal_binding
import offline_registry
import private_build
import private_prepare
import private_records
import protected_inputs

ROOT = Path('/root/fdec313-q5-adaptive-v2-20261207')
WORK = ROOT / 'private-build-v1'
UNIT = 'fdec313-private-build-v1'
PIN = ROOT / 'private-build-terminal-pin-v1.json'


def verify():
    """Return private evidence and binary bindings; caller must not publish it."""
    for path in (Path('/root'), ROOT, WORK):
        private_prepare.private_directory(path)
    pin_data = protected_inputs.read_private(PIN)
    pin = json.loads(pin_data, object_pairs_hook=private_records.unique_object)
    if (not isinstance(pin, dict) or set(pin) != {'schema', 'manifest', 'terminal_sha256'}
            or pin['schema'] != 'fdec313-private-build-pin/v1' or pin['manifest'] != build_terminal_binding.MANIFEST
            or not isinstance(pin['terminal_sha256'], str) or re.fullmatch(r'[0-9a-f]{64}', pin['terminal_sha256']) is None):
        raise RuntimeError('private build pin differs')
    expected_inputs = build_inputs.verify()
    gate_data = protected_inputs.read_private(ROOT / (UNIT + '-gate.json'))
    receipt_data = protected_inputs.read_private(WORK / 'stage-completion.json')
    build_data = protected_inputs.read_private(WORK / 'build.json')
    terminal_data = protected_inputs.read_private(ROOT / (UNIT + '-terminal.json'))
    binding = build_terminal_binding.verify(gate_data, receipt_data, build_data, terminal_data,
                                            expected_inputs, pin['terminal_sha256'])
    for path, digest in binding['artifacts']:
        if private_build.sha(Path(path)) != digest:
            raise RuntimeError('private build artifact differs')
    if private_build.check_tools() != binding['system_tools']:
        raise RuntimeError('system build tools differ')
    build = json.loads(build_data, object_pairs_hook=private_records.unique_object)
    lock_data = private_build.read_source(ROOT / 'source' / 'Cargo.lock', private_build.CARGO_LOCK_SHA)
    for mode in ('default', 'private'):
        if private_build.configuration(WORK / ('target-' + mode)) != build['builds'][mode]['native']:
            raise RuntimeError('native configuration differs')
        if offline_registry.verify_staged(lock_data, WORK / ('cargo-' + mode)) != build['builds'][mode]['registry']:
            raise RuntimeError('offline registry changed after build')
    if (protected_inputs.verify() != expected_inputs['state']
            or hashlib.sha256(private_prepare.expected_guard()).hexdigest() != expected_inputs['guard_sha256']
            or build_inputs.source_identity.verify_candidate(ROOT / 'fdec313-base.tar', ROOT / 'fdec313-overlay-v2.tar',
                                                             ROOT / 'source') != expected_inputs['source']
            or private_build.check_tools() != binding['system_tools']):
        raise RuntimeError('comparison inputs changed during verification')
    for path, digest in binding['artifacts']:
        if private_build.sha(Path(path)) != digest:
            raise RuntimeError('private build artifact changed during verification')
    for path, data in ((PIN, pin_data), (ROOT / (UNIT + '-gate.json'), gate_data),
                       (WORK / 'stage-completion.json', receipt_data), (WORK / 'build.json', build_data),
                       (ROOT / (UNIT + '-terminal.json'), terminal_data)):
        if protected_inputs.read_private(path) != data:
            raise RuntimeError('build evidence changed')
    return {'inputs': expected_inputs, 'build': binding, 'pin_sha256': hashlib.sha256(pin_data).hexdigest(),
            'default_binary': build['builds']['default']['binary'],
            'private_binary': build['builds']['private']['binary']}
