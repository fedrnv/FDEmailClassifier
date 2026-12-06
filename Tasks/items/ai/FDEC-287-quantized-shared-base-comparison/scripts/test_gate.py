#!/usr/bin/env python3
"""Synthetic negative tests for the preflight gate; no model inputs are read."""
import json
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, '/root/fdec287-shared-quantized-20261206')
import run_case as case


def binary(bad_code=False, bad_repeat=False):
    result = bytearray(b'FDLORA1\0' + struct.pack('<Q', 10))
    def security(phase):
        result.extend(struct.pack('<IiI', phase, 0, 32))
        result.extend(struct.pack('<32f', *([0.25] * 32)))
    def record(sample, role, repeat):
        raw = b'changed' if bad_repeat and repeat and role == 0 else b'synthetic'
        code = 1 if bad_code and sample == 2 and role == 0 else 0
        result.extend(struct.pack('<IIIiIIQ', sample, role, repeat, code, 1, len(raw), 12))
        result.extend(raw)
    security(0)
    for index in range(24):
        for role in (0,1): record(index, role, 0)
    for role in (0,1,0,1): record(0, role, 1)
    security(1)
    return bytes(result)


class GateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='fdec287-gate-')
        self.root = Path(self.tmp.name)
        self.corpus = 'a' * 64
        self.inputs = [(Path('/unused/base'), 'b'*64, 10), (Path('/unused/a'), 'c'*64, 11), (Path('/unused/b'), 'd'*64, 12)]
        self.original_root = case.ROOT
        case.ROOT = self.root
        self.patch = mock.patch.object(case, 'technical_inputs', return_value=self.inputs)
        self.patch.start()
        for name in ('tech-f16-v2','tech-q8-v2','tech-q4-v2'):
            self.write_case(name, binary())

    def tearDown(self):
        self.patch.stop()
        case.ROOT = self.original_root
        self.tmp.cleanup()

    def write_case(self, name, data, **changes):
        target = self.root/(name+'.bin'); target.write_bytes(data); os.chmod(target,0o600)
        report = {'phase':'complete','mode':name,'adapter_effect_checked':True,'real_mail':False,
                  'probe_sha256':case.PROBE_BINARY_SHA,'corpus_sha256':self.corpus,
                  'unit':'fdec287-case-v1-'+name,'runner_sha256':case.common.sha(Path(case.__file__)),
                  'output_sha256':case.common.sha(target),
                  'inputs':[{'sha256':item[1],'size':item[2]} for item in self.inputs]}
        report.update(changes)
        path = self.root/(name+'.json'); path.write_text(json.dumps(report),encoding='ascii'); os.chmod(path,0o600)
        unit = 'fdec287-case-v1-'+name
        proof = {'phase':'complete','unit':unit,'controller_sha256':case.CONTROLLER_SHA,
                 'runner_sha256':case.common.sha(Path(case.__file__)),
                 'report_sha256':case.common.sha(path),'output_sha256':case.common.sha(target),
                 'status':{'LoadState':'loaded','ActiveState':'active','SubState':'exited',
                           'Result':'success','ExecMainCode':'1','ExecMainStatus':'0','ControlGroup':''}}
        path = self.root/(name+'-terminal.json'); path.write_text(json.dumps(proof),encoding='ascii'); os.chmod(path,0o600)

    def test_valid(self):
        case.verify_technical_gate(self.corpus)

    def test_wrong_input_identity_rejected(self):
        self.write_case('tech-q8-v2', binary(), inputs=[{'sha256':'e'*64,'size':10}])
        with self.assertRaises(RuntimeError): case.verify_technical_gate(self.corpus)

    def test_wrong_runner_or_unit_rejected(self):
        self.write_case('tech-q8-v2', binary(), runner_sha256='f'*64)
        with self.assertRaises(RuntimeError): case.verify_technical_gate(self.corpus)
        self.write_case('tech-q8-v2', binary(), unit='unexpected')
        with self.assertRaises(RuntimeError): case.verify_technical_gate(self.corpus)

    def test_corrupt_output_rejected(self):
        path = self.root/'tech-q8-v2.bin'; path.write_bytes(b'changed')
        with self.assertRaises(RuntimeError): case.verify_technical_gate(self.corpus)

    def test_terminal_failure_and_wrong_controller_rejected(self):
        path = self.root/'tech-q8-v2-terminal.json'
        proof = json.loads(path.read_bytes()); proof['status']['ExecMainStatus'] = '1'
        path.write_text(json.dumps(proof),encoding='ascii')
        with self.assertRaises(RuntimeError): case.verify_technical_gate(self.corpus)
        proof['status']['ExecMainStatus'] = '0'; proof['controller_sha256'] = 'f'*64
        path.write_text(json.dumps(proof),encoding='ascii')
        with self.assertRaises(RuntimeError): case.verify_technical_gate(self.corpus)

    def test_native_error_and_repeat_mismatch_rejected(self):
        self.write_case('tech-q8-v2', binary(bad_code=True))
        with self.assertRaises(RuntimeError): case.verify_technical_gate(self.corpus)
        self.write_case('tech-q8-v2', binary(bad_repeat=True))
        with self.assertRaises(RuntimeError): case.verify_technical_gate(self.corpus)


if __name__ == '__main__':
    unittest.main()
