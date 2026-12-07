#!/usr/bin/env python3
"""Construct an exact test-only selected/technical tuple list in memory."""
import re

HEADER = 'fdec-private-shared-guard/v1'
TECH_BASE = '82375ce4e708eac9cb5e33c70872a0b2a724b3db6b60d8b5df13a071c7b6b9da'
TECH_FIRST = '50254df4061463b9d208e618645c2e123ab792c28df35dc326a8dee804d4fca1'
TECH_SECOND = '34c08a3323105cc08549d00f0ddbe516723b1439932debf4da32556c1f812c57'


def digest(value):
    if not isinstance(value, str) or re.fullmatch(r'[0-9a-f]{64}', value) is None:
        raise ValueError('invalid digest format')
    return value


def build_guard(selected_bytes, manifest, metadata, technical_bytes):
    """Reject non-exact selected tuples; return only three selected and three technical tuples."""
    if not isinstance(metadata, dict) or set(metadata) != {'q5_sha256', 'q5_size'}:
        raise ValueError('invalid selected metadata')
    base = digest(metadata['q5_sha256'])
    if type(metadata['q5_size']) is not int or metadata['q5_size'] <= 0 or base == TECH_BASE:
        raise ValueError('invalid selected candidate')
    files = manifest.get('files') if isinstance(manifest, dict) else None
    if not isinstance(files, list):
        raise ValueError('invalid manifest')

    def adapter(name):
        matches = [row for row in files if isinstance(row, dict) and row.get('path') == name]
        if len(matches) != 1:
            raise ValueError('ambiguous adapter')
        return digest(matches[0].get('sha256'))

    first = adapter('providers/833_step650/adapter-f16.gguf')
    second = adapter('providers/1234_step960/adapter-f16.gguf')
    if first == second:
        raise ValueError('selected adapters must be distinct')
    selected = [f'general-833 {base} {first}', f'general-1234 {base} {second}', f'security {base} -']
    technical = [f'general-833 {TECH_BASE} {TECH_FIRST}', f'general-1234 {TECH_BASE} {TECH_SECOND}', f'security {TECH_BASE} -']
    try:
        selected_lines = selected_bytes.decode('ascii').splitlines()
        technical_lines = technical_bytes.decode('ascii').splitlines()
    except (AttributeError, UnicodeDecodeError) as error:
        raise ValueError('invalid guard encoding') from error
    if (len(selected_lines) != 4 or selected_lines[0] != HEADER
            or set(selected_lines[1:]) != set(selected) or len(set(selected)) != 3):
        raise ValueError('selected tuples differ')
    if not technical_lines or technical_lines[0] != HEADER or any(technical_lines.count(line) != 1 for line in technical):
        raise ValueError('technical tuples differ')
    if set(selected) & set(technical):
        raise ValueError('selected and technical tuples overlap')
    return ('\n'.join([HEADER, *selected, *technical]) + '\n').encode('ascii')
