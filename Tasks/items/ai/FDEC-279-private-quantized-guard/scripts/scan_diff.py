#!/usr/bin/env python3
"""Reject a proposed public diff containing private derivative identities."""
import sys
from pathlib import Path

ROOT=Path('/root/fdec279-private-v3-20261205')
lines=(ROOT/'private-guard.txt').read_text(encoding='ascii').splitlines()
if len(lines)!=7 or lines[0]!='fdec-private-guard/v1': raise RuntimeError('invalid private identity list')
identities=[line.split(' ')[1].encode('ascii') for line in lines[1:]]
diff=sys.stdin.buffer.read().lower()
if not diff or any(value in diff for value in identities): raise RuntimeError('public diff empty or contains private identity')
print('PASS: proposed public diff contains no private derivative identities.')
