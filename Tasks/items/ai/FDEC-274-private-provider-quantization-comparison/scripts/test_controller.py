#!/usr/bin/env python3
"""Exercise the stopped-unit and corrupt-report failure paths without a model."""
import json
import tempfile
from pathlib import Path
from unittest.mock import patch
import run_all


def run_case(root, with_report, corrupt):
    (root / 'corpus.bin').write_bytes(b'artificial fixture')
    if with_report:
        output = root / 'provider_833-F16.bin'
        output.write_bytes(b'protected fixture output')
        report = {'role': 'provider_833', 'format': 'F16', 'inputs': 16,
                  'output_sha256': '0' * 64 if corrupt else run_all.diagnostic.sha(output),
                  'corpus_sha256': run_all.diagnostic.sha(root / 'corpus.bin')}
        (root / 'provider_833-F16.json').write_text(json.dumps(report), encoding='ascii')
    # Simulate systemd reporting success while no completed case report exists.
    # The output paths are created during the fake unit, not before invocation.
    def fake_run(*args, **kwargs):
        if with_report:
            data = (root / 'fixture-report').read_text(encoding='ascii')
            (root / 'provider_833-F16.json').write_text(data, encoding='ascii')
            (root / 'provider_833-F16.bin').write_bytes(b'protected fixture output')

    if with_report:
        (root / 'fixture-report').write_text((root / 'provider_833-F16.json').read_text(encoding='ascii'), encoding='ascii')
        (root / 'provider_833-F16.json').unlink()
        (root / 'provider_833-F16.bin').unlink()
    with patch.object(run_all, 'ROOT', root), patch.object(run_all, 'CASES', [('provider_833', 'F16')]), \
         patch.object(run_all, 'verify_inputs'), patch.object(run_all.subprocess, 'run', side_effect=fake_run):
        try:
            run_all.main()
        except RuntimeError:
            if with_report and not corrupt:
                raise
            return
        if not with_report or corrupt:
            raise AssertionError('missing or corrupt report accepted')


def main():
    for with_report, corrupt in ((False, False), (True, True), (True, False)):
        with tempfile.TemporaryDirectory(prefix='fdec274-controller-') as name:
            run_case(Path(name), with_report, corrupt)
    print('PASS: stopped units and corrupt reports fail closed')


if __name__ == '__main__':
    main()
