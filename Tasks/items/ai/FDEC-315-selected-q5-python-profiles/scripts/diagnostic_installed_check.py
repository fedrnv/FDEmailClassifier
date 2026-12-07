#!/usr/bin/env python3
"""Check installed diagnostic extensions without loading model weights."""
import hashlib
import json
import os
from pathlib import Path
import sys
import zipfile

ROOT = Path('/root/fdec315-selected-q5-python-20261207')
WORK = ROOT / 'diagnostic-build-v1'
WHEEL = 'fdemailclassifier-0.0.0-cp313-cp313-linux_x86_64.whl'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    if (os.geteuid() != 0 or sys.version_info[:2] != (3, 13) or sys.flags.isolated != 1
            or len(sys.argv) != 2 or sys.argv[1] not in ('default', 'private')):
        raise RuntimeError('invalid diagnostic inspection')
    mode = sys.argv[1]
    environment = ROOT / ('diag-env-' + mode + '-v1')
    if Path(sys.prefix).resolve() != environment:
        raise RuntimeError('unexpected diagnostic environment')
    wheel = WORK / ('wheels-' + mode) / WHEEL
    inspection = json.loads((WORK / 'inspection-v1.json').read_bytes())[mode]
    if sha(wheel.read_bytes()) != inspection['wheel_sha256']:
        raise RuntimeError('diagnostic wheel changed')
    import fdemailclassifier as fdec
    from fdemailclassifier import _native
    wrapper, extension = Path(fdec.__file__).resolve(), Path(_native.__file__).resolve()
    if not wrapper.is_relative_to(environment) or not extension.is_relative_to(environment):
        raise RuntimeError('unexpected diagnostic module')
    if sha(extension.read_bytes()) != inspection['extension_sha256']:
        raise RuntimeError('diagnostic extension changed')
    with zipfile.ZipFile(wheel) as archive:
        if (sha(extension.read_bytes()) != sha(archive.read(inspection['extension_path']))
                or sha(wrapper.read_bytes()) != sha(archive.read('fdemailclassifier/__init__.py'))):
            raise RuntimeError('diagnostic installation differs')
    if (not hasattr(_native, 'prepare_quantized_candidate')
            or any(hasattr(_native, name) for name in ('_synthetic_self_test', '_synthetic_selected_classifier',
                                                        '_synthetic_bound_classifier'))):
        raise RuntimeError('unexpected diagnostic API')
    print('Diagnostic installed extension checked:', mode)


if __name__ == '__main__':
    main()
