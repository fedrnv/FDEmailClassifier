#!/usr/bin/env python3
"""Check selected tuple markers in private/default test executables in memory.

Identities and binary contents are private. This check is not a replacement
for pinned source, authenticated input, build and terminal evidence, and it
does not prove that the selected model has run or is permitted in production.
"""
import re


def verify(default_binary, private_binary, identities):
    if not isinstance(default_binary, bytes) or not default_binary or not isinstance(private_binary, bytes) or not private_binary:
        raise ValueError('invalid executable data')
    if (not isinstance(identities, (list, tuple)) or len(identities) != 3
            or any(not isinstance(value, bytes) or re.fullmatch(rb'[0-9a-f]{64}', value) is None for value in identities)
            or len(set(identities)) != 3):
        raise ValueError('invalid private tuple identities')
    if any(value in default_binary for value in identities):
        raise ValueError('default executable contains selected tuple identity')
    if any(value not in private_binary for value in identities):
        raise ValueError('private executable lacks selected tuple identity')
    return True
