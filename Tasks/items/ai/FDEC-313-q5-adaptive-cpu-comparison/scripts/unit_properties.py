#!/usr/bin/env python3
"""Validate the live systemd properties before releasing a private stage."""
import re

EXPECTED = {
    'LoadState': 'loaded',
    'ActiveState': 'active',
    'SubState': 'running',
    'RuntimeMaxUSec': '30min',
    'CPUQuotaPerSecUSec': '2s',
    'MemoryMax': '9663676416',
    'MemorySwapMax': '0',
    'TasksMax': '128',
    'UMask': '0077',
    'LimitCORE': '0',
    'StandardInput': 'null',
    'StandardOutput': 'null',
    'StandardError': 'null',
    'User': 'root',
    'ReadWritePaths': '/root/fdec313-q5-adaptive-v2-20261207',
    'PrivateNetwork': 'yes',
    'PrivateTmp': 'yes',
    'ProtectSystem': 'strict',
    'NoNewPrivileges': 'yes',
    'Restart': 'no',
    'RestrictAddressFamilies': 'AF_ALG',
}


def parse(text):
    fields = {}
    for line in text.splitlines():
        key, separator, value = line.partition('=')
        if not separator or not key or key in fields:
            raise ValueError('invalid or duplicate unit property')
        fields[key] = value
    return fields


def validate(fields, unit, runtime='30min'):
    """Return the live main PID only when every required property is exact."""
    if not isinstance(unit, str) or re.fullmatch(r'fdec313-[a-z0-9-]{1,60}', unit) is None:
        raise ValueError('invalid stage unit name')
    if set(fields) != set(EXPECTED) | {'MainPID', 'ControlGroup', 'InvocationID'}:
        raise ValueError('unit property inventory differs')
    if runtime not in ('30min', '1h 30min', '3h'):
        raise ValueError('invalid stage runtime')
    expected = dict(EXPECTED, RuntimeMaxUSec=runtime)
    if any(fields.get(key) != value for key, value in expected.items()):
        raise ValueError('unit isolation property differs')
    if fields['ControlGroup'] != '/system.slice/' + unit + '.service':
        raise ValueError('unit cgroup differs')
    if (not fields['MainPID'].isascii() or not fields['MainPID'].isdigit()
            or len(fields['MainPID']) > 10 or not 1 < int(fields['MainPID']) <= 4294967295):
        raise ValueError('unit main process is absent')
    invocation = fields['InvocationID']
    if len(invocation) != 32 or any(ch not in '0123456789abcdef' for ch in invocation):
        raise ValueError('unit invocation identity missing')
    return int(fields['MainPID'])
