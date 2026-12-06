#!/usr/bin/env python3
"""Exercise the acceptance parser on missing and ambiguous probe output."""
import importlib.util
from pathlib import Path

here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('check_probe',here/'check_probe.py')
checker = importlib.util.module_from_spec(spec); spec.loader.exec_module(checker)
out = ('running 1 test\ntest a::fdec307_q5_k_native_observation ... ok\n'
       'test result: ok. 1 passed; 0 failed; 0 ignored; 1 filtered out\n')
default = 'FDEC307 default denied roles=3\n'
qualified = ('FDEC307 synthetic role=2\n'*3+'FDEC307 synthetic role=0\n'*2
             +'FDEC307 synthetic role=1\n'*2+'FDEC307 synthetic general role=0\n'
             +'FDEC307 synthetic general role=1\nFDEC307 qualified complete roles=3\n')
checker.validate(out,default,'default'); checker.validate(out,qualified,'qualified')
for case in ((out.replace('running 1 test','running 0 tests'),default,'default'),
             (out+out,default,'default'),(out,'','default'),
             (out,qualified.replace('FDEC307 synthetic role=2\n','',1),'qualified'),
             (out,default+qualified,'default'),(out,qualified,'unknown')):
    try:
        checker.validate(*case)
    except ValueError:
        pass
    else:
        raise AssertionError('invalid test evidence accepted')
print('PASS: missing, duplicate and wrong-mode probe evidence rejected')
