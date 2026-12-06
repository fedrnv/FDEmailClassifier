"""Fail-closed reconciliation of transient FDEC-283 comparison units."""
import subprocess
from pathlib import Path


def terminal(unit):
    if not unit.startswith('fdec283-case-') or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_' for c in unit):
        return False
    name = unit+'.service'
    result = subprocess.run(['/usr/bin/systemctl', 'show', name, '--property=LoadState', '--property=ActiveState',
                             '--property=SubState', '--property=ControlGroup', '--no-pager'], stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, check=False)
    if result.returncode != 0:
        return False
    fields = {}
    for line in result.stdout.splitlines():
        key, sep, value = line.partition('=')
        if not sep or key in fields:
            return False
        fields[key] = value
    if set(fields) != {'LoadState', 'ActiveState', 'SubState', 'ControlGroup'}:
        return False
    if fields['LoadState'] not in ('loaded', 'not-found'):
        return False
    if fields['ActiveState'] not in ('inactive', 'failed') or fields['SubState'] not in ('dead', 'failed'):
        return False
    group = fields['ControlGroup']
    expected = '/system.slice/'+name
    if group and group != expected:
        return False
    path = Path('/sys/fs/cgroup')/expected.lstrip('/')
    if not path.exists():
        return not group
    try:
        events = dict(line.split() for line in (path/'cgroup.events').read_text(encoding='ascii').splitlines())
    except (OSError, ValueError):
        return False
    return events.get('populated') == '0'
