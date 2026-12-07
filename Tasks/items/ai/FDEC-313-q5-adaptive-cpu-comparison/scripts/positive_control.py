#!/usr/bin/env python3
"""Validate the retained random-Q5 technical output against its pinned manifest."""
import hashlib
import json
import re
from pathlib import Path
import private_records

ROOT = Path('/root/fdec313-q5-adaptive-v2-20261207')
FILES = (ROOT / 'technical-general.log', ROOT / 'technical-security.log', ROOT / 'technical-case' / 'results.jsonl')


def verify(manifest_data, contents, expected_manifest_sha, parser):
    if (not isinstance(manifest_data, bytes) or not isinstance(expected_manifest_sha, str)
            or re.fullmatch(r'[0-9a-f]{64}', expected_manifest_sha) is None
            or hashlib.sha256(manifest_data).hexdigest() != expected_manifest_sha
            or not isinstance(contents, (list, tuple)) or len(contents) != len(FILES)
            or any(not isinstance(value, bytes) for value in contents)):
        raise ValueError('technical positive manifest differs')
    lines = manifest_data.decode('ascii').splitlines()
    if len(lines) != len(FILES):
        raise ValueError('technical positive inventory differs')
    for line, path, data in zip(lines, FILES, contents):
        if line != hashlib.sha256(data).hexdigest() + '  ' + str(path):
            raise ValueError('technical positive output differs')
    general, security = (contents[0].decode('utf-8'), contents[1].decode('utf-8'))
    records = [json.loads(line, object_pairs_hook=private_records.unique_object) for line in contents[2].splitlines()]
    parser.check(general, security, records)
    return True
