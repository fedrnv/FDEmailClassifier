#!/usr/bin/env python3
"""Bind artificial test authority to original prompt and synthetic metadata."""
import hashlib
import importlib.util
import json
import os
import stat
from pathlib import Path

ROOT = Path('/root/fdec278-cpu-v2-20261205')
DATA = Path('/root/fdec272-release-20261205')
ORIGINAL = Path('/root/fdec265-full-smoke-20261205/cache')
SOURCE = DATA / 'source/Tasks/items/ai/FDEC-272-private-runtime-memory-comparison/scripts/prepare_fixtures.py'
SOURCE_SHA = '16ceaca24ad5d192c4cf957078392c71cca81c2c09ab8f0c7891832e4ce9dea7'
PROMPT_SHA = '09e43e81d3fab86b2f7f0de295f635479d0fddf62c33007c72970a02a89bc94c'


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def main():
    os.umask(0o077)
    if os.geteuid() != 0 or stat.S_IMODE(ROOT.stat().st_mode) != 0o700:
        raise RuntimeError('private root required')
    if sha(SOURCE) != SOURCE_SHA:
        raise RuntimeError('fixture authority source changed')
    spec = importlib.util.spec_from_file_location('fixture', SOURCE)
    fixture = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fixture)
    values = fixture.identities()
    fixture.verify_inputs(values)
    prompt = ORIGINAL / (PROMPT_SHA + '.json')
    fixture.secure_file(prompt)
    if sha(prompt) != PROMPT_SHA:
        raise RuntimeError('prompt identity mismatch')
    prompt_size = prompt.stat().st_size
    base = DATA / 'cache-F16'
    manifest = json.loads((base / 'manifest.bin').read_bytes())
    description = json.loads((base / 'description.bin').read_bytes())
    original_description = Path('/root/fdec265-full-smoke-20261205/description.bin')
    if sha(original_description) != '5406ce2eac1606d55371e0429e8fc820062c2887deb7c0456d7c1de5448c1249':
        raise RuntimeError('original description mismatch')
    original = json.loads(original_description.read_bytes())
    for key, provider in description['general_providers'].items():
        provider['inference_contract_sha256'] = original['general_providers'][key]['inference_contract_sha256']
    desc = fixture.encoded(description)
    desc_hash = hashlib.sha256(desc).hexdigest()
    cache = ROOT / 'cache'
    cache.mkdir(mode=0o700)
    for entry in manifest['files']:
        path = entry['path']
        if path == 'classifier.json':
            entry['sha256'], entry['size'] = desc_hash, len(desc)
            continue
        if path == 'runtime-contract.json':
            entry['sha256'], entry['size'] = PROMPT_SHA, prompt_size
            source = prompt
        else:
            extension = Path(path).suffix
            source = base / (entry['sha256'] + extension)
        target = cache / (entry['sha256'] + Path(path).suffix)
        if not target.exists():
            os.link(source, target, follow_symlinks=False)
    raw = fixture.encoded(manifest)
    (cache / 'manifest.bin').write_bytes(raw)
    (cache / 'description.bin').write_bytes(desc)
    (cache / 'authority.json').write_bytes(fixture.encoded(fixture.authority(raw, desc)))
    inputs = [{'subject': 'Artificial calendar reminder', 'body': 'A fictional meeting is scheduled for next week.'},
              {'subject': 'Artificial delivery notice', 'body': 'A fictional parcel will arrive tomorrow.'}]
    (ROOT / 'inputs.json').write_bytes(fixture.encoded(inputs))
    print('Prepared synthetic-only signed fixture with authenticated original prompt.')


if __name__ == '__main__':
    main()
