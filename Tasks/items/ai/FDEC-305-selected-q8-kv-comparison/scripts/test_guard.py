#!/usr/bin/env python3
"""Exercise exact tuple assembly without private model identities."""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('prepare', HERE/'prepare.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
base, first, second = 'a'*64, 'b'*64, 'c'*64
manifest = {'files':[{'path':'providers/833_step650/adapter-f16.gguf','sha256':first},
                     {'path':'providers/1234_step960/adapter-f16.gguf','sha256':second}]}
metadata = {'q8_sha256':base}
header = 'fdec-private-shared-guard/v1\n'
selected = (header+f'general-833 {base} {first}\ngeneral-1234 {base} {second}\nsecurity {base} -\n').encode()
result = m.guard_contents(selected,manifest,metadata)
assert len(result.splitlines()) == 7 and len(set(result.splitlines()[1:])) == 6
for invalid in (selected+f'security {"d"*64} -\n'.encode(), selected.replace(first.encode(),second.encode(),1), selected.replace(header.encode(),b'wrong\n')):
    try:
        m.guard_contents(invalid,manifest,metadata)
    except RuntimeError:
        pass
    else:
        raise AssertionError('unexpected tuple was accepted')
assert "for name in ('build','baseline','small'):" in (HERE/'prepare.py').read_text('utf-8')
print('PASS: exact selected and technical tuple allowlist and prior proof names')
