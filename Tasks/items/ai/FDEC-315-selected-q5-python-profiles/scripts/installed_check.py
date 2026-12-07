#!/usr/bin/env python3
"""Verify installed wheel and extension bytes without loading model weights."""
import hashlib
import json
import os
from pathlib import Path
import sys
import zipfile

ROOT = Path('/root/fdec315-selected-q5-python-20261207')
PRIOR = Path('/root/fdec032-quantized-python-20261207')
WHEEL = 'fdemailclassifier-0.0.0-cp313-cp313-linux_x86_64.whl'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    if os.geteuid() != 0 or sys.version_info[:2] != (3, 13) or sys.flags.isolated != 1:
        raise RuntimeError('invalid inspection interpreter')
    if len(sys.argv) != 2 or sys.argv[1] not in ('private', 'default'):
        raise RuntimeError('invalid inspection mode')
    mode = sys.argv[1]
    environment = ROOT / ('env-' + mode + '-v1')
    if Path(sys.prefix).resolve() != environment:
        raise RuntimeError('unexpected environment')
    wheel = (ROOT / 'private-build-v1/wheels' / WHEEL if mode == 'private'
             else PRIOR / 'wheels-linux-optimized-v1' / WHEEL)
    wheel_digest = sha(wheel.read_bytes())
    if mode == 'private':
        inspection = json.loads((ROOT / 'private-build-v1/inspection-v1.json').read_bytes())
        if wheel_digest != inspection['wheel_sha256']:
            raise RuntimeError('private wheel changed')
    elif wheel_digest != '994cdf1c809c1938876f7b10553f4aa12c3703afef3a49bc8c6391612ff8c6a5':
        raise RuntimeError('ordinary wheel changed')
    import fdemailclassifier as fdec
    from fdemailclassifier import _native
    wrapper, extension = Path(fdec.__file__).resolve(), Path(_native.__file__).resolve()
    if not wrapper.is_relative_to(environment) or not extension.is_relative_to(environment):
        raise RuntimeError('unexpected installed module origin')
    with zipfile.ZipFile(wheel) as archive:
        extensions = [name for name in archive.namelist()
                      if name.startswith('fdemailclassifier/_native.') and name.endswith('.so')]
        if len(extensions) != 1 or sha(extension.read_bytes()) != sha(archive.read(extensions[0])):
            raise RuntimeError('installed extension differs from wheel')
        if sha(wrapper.read_bytes()) != sha(archive.read('fdemailclassifier/__init__.py')):
            raise RuntimeError('installed wrapper differs from wheel')
    if (not hasattr(_native, 'prepare_quantized_candidate')
            or any(hasattr(_native, name) for name in ('_synthetic_self_test', '_synthetic_selected_classifier',
                                                        '_synthetic_bound_classifier'))):
        raise RuntimeError('unexpected extension feature surface')
    print('Installed wheel origin, bytes and feature surface match:', mode)


if __name__ == '__main__':
    main()
