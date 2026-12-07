#!/usr/bin/env python3
"""Bind prepared test inputs and complete diagnostic source before a build."""
import hashlib
import json
import re
import types
from pathlib import Path
import preparation_binding
import private_prepare
import private_records
import positive_control
import protected_inputs
import source_identity

ROOT = Path('/root/fdec313-q5-adaptive-v2-20261207')
UNIT = 'fdec313-private-prepare-v1'
PREP_MANIFEST = 'dc4c6de67763cd0849a62064f7405e2e5aac2dbf066832f52ffc67f0c888943b'
PIN = ROOT / 'private-preparation-terminal-pin-v1.json'
DENIAL = ROOT / 'technical-denial-v2.json'
DENIAL_SHA = '4b0d6977113d6305c0a3bb0df421de7f9dd41b40ec88e15c5c0d921b75fd313b'
BOUNDARY = ROOT / 'technical-boundary-v1' / 'summary.json'
BOUNDARY_SHA = '84c7fe617e2d2c883db89eb7c9962a55b151df7936b268948fb41ab627a3dc97'
CHECK_TECHNICAL_SHA = 'f23221f60a74818e8ed3d4e5504ae7281cecc8d197950df61c05fade14218d2b'


def control_summary(path, digest, expected):
    raw = protected_inputs.read_private(path)
    if hashlib.sha256(raw).hexdigest() != digest:
        raise RuntimeError('technical control identity differs')
    if json.loads(raw, object_pairs_hook=private_records.unique_object) != expected:
        raise RuntimeError('technical control result differs')


def verify():
    """Return private evidence only; callers must keep it in root-private files."""
    for path in (Path('/root'), ROOT, ROOT / 'source', private_prepare.DESTINATION):
        private_prepare.private_directory(path)
    pin_data = protected_inputs.read_private(PIN)
    pin = json.loads(pin_data, object_pairs_hook=private_records.unique_object)
    if (not isinstance(pin, dict)
            or set(pin) != {'schema', 'manifest', 'terminal_sha256', 'technical_output_sha256'}
            or pin['schema'] != 'fdec313-private-preparation-pin/v1' or pin['manifest'] != PREP_MANIFEST
            or not isinstance(pin['terminal_sha256'], str)
            or re.fullmatch(r'[0-9a-f]{64}', pin['terminal_sha256']) is None
            or not isinstance(pin['technical_output_sha256'], str)
            or re.fullmatch(r'[0-9a-f]{64}', pin['technical_output_sha256']) is None):
        raise RuntimeError('preparation pin differs')
    controls = ((DENIAL, DENIAL_SHA, {'schema': 'fdec313-random-q5-default-denial/v1', 'phase': 'complete',
                                      'tests': 1, 'passed': 1, 'failed': 0, 'ignored': 0}),
                (BOUNDARY, BOUNDARY_SHA, {'schema': 'fdec313-random-adaptive-boundaries/v1', 'phase': 'complete',
                                          'tests': 9, 'passed': 9}))
    for path, digest, result in controls:
        control_summary(path, digest, result)
    parser_path = Path(__file__).resolve().parent / 'check_technical.py'
    parser_data = protected_inputs.read_private(parser_path)
    if hashlib.sha256(parser_data).hexdigest() != CHECK_TECHNICAL_SHA:
        raise RuntimeError('technical positive parser differs')
    parser = types.ModuleType('fdec313_pinned_technical_parser')
    parser.__file__ = str(parser_path)
    exec(compile(parser_data, str(parser_path), 'exec'), parser.__dict__)
    positive_manifest = protected_inputs.read_private(ROOT / 'technical-output.sha256')
    positive_contents = [protected_inputs.read_private(path) for path in positive_control.FILES]
    positive_control.verify(positive_manifest, positive_contents, pin['technical_output_sha256'], parser)
    prepared = private_prepare.DESTINATION
    gate_data = protected_inputs.read_private(ROOT / (UNIT + '-gate.json'))
    receipt_data = protected_inputs.read_private(prepared / 'stage-completion.json')
    preparation_data = protected_inputs.read_private(prepared / 'preparation.json')
    guard_data = protected_inputs.read_private(prepared / 'guard-list.txt')
    corpus_data = protected_inputs.read_private(prepared / 'corpus.json')
    terminal_data = protected_inputs.read_private(ROOT / (UNIT + '-terminal.json'))
    state = protected_inputs.verify()
    guard = private_prepare.expected_guard()
    binding = preparation_binding.verify(gate_data, receipt_data, preparation_data, guard_data, corpus_data,
                                         terminal_data, PREP_MANIFEST, state, guard, pin['terminal_sha256'])
    source = source_identity.verify_candidate(ROOT / 'fdec313-base.tar', ROOT / 'fdec313-overlay-v2.tar', ROOT / 'source')
    if protected_inputs.verify() != state or private_prepare.expected_guard() != guard:
        raise RuntimeError('private source changed during verification')
    if protected_inputs.read_private(PIN) != pin_data:
        raise RuntimeError('preparation pin changed')
    for path, data in ((ROOT / (UNIT + '-gate.json'), gate_data),
                       (prepared / 'stage-completion.json', receipt_data),
                       (prepared / 'preparation.json', preparation_data),
                       (prepared / 'guard-list.txt', guard_data),
                       (prepared / 'corpus.json', corpus_data),
                       (ROOT / (UNIT + '-terminal.json'), terminal_data),
                       (parser_path, parser_data), (ROOT / 'technical-output.sha256', positive_manifest),
                       *zip(positive_control.FILES, positive_contents)):
        if protected_inputs.read_private(path) != data:
            raise RuntimeError('preparation chain changed')
    for path, digest, result in controls:
        control_summary(path, digest, result)
    return {'state': state, 'binding': binding, 'source': source,
            'pin_sha256': hashlib.sha256(pin_data).hexdigest(),
            'guard_sha256': hashlib.sha256(guard_data).hexdigest(),
            'corpus_sha256': hashlib.sha256(corpus_data).hexdigest()}
