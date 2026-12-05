#!/usr/bin/env python3
"""Compare GGUF tensor structure and tokenizer metadata; do not print model data."""
import collections
import gc
import hashlib
import json
import os
import sys
from pathlib import Path

os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '2'
sys.path.insert(0, '/root/fdec-linux-build-20261204/llama/gguf-py')
from gguf import GGUFReader  # pinned, independently checked source
import quantize_candidates_v2 as conversion

ROOT = conversion.ROOT
OUTPUT = ROOT/'quantized-v1'
TYPES = {'Q8_0': 7, 'Q4_K_M': 15}


def fingerprint(reader, prefix):
    keys = sorted(k for k in reader.fields if k.startswith(prefix))
    if not keys:
        raise RuntimeError('missing required model metadata')
    digest = hashlib.sha256()
    for key in keys:
        field = reader.fields[key]
        name = key.encode('utf-8')
        digest.update(len(name).to_bytes(8, 'little')); digest.update(name)
        for item in field.types:
            digest.update(int(item).to_bytes(4, 'little'))
        digest.update(len(field.data).to_bytes(8, 'little'))
        for index in field.data:
            data = field.parts[index].tobytes()
            digest.update(len(data).to_bytes(8, 'little')); digest.update(data)
    return digest.hexdigest()


def inspect(path):
    reader = GGUFReader(path, 'r')
    arch_field = reader.get_field('general.architecture')
    type_field = reader.get_field('general.file_type')
    if arch_field is None or type_field is None:
        raise RuntimeError('missing model identity metadata')
    tensors = {}
    types = collections.Counter()
    total = path.stat().st_size
    for tensor in reader.tensors:
        if tensor.name in tensors or tensor.data_offset < 0 or tensor.data_offset + tensor.n_bytes > total:
            raise RuntimeError('invalid tensor layout')
        tensors[tensor.name] = (tuple(int(x) for x in tensor.shape), int(tensor.n_elements))
        types[tensor.tensor_type.name] += 1
    if not tensors:
        raise RuntimeError('empty tensor layout')
    architecture = arch_field.contents()
    if type(architecture) is not str or not architecture:
        raise RuntimeError('invalid architecture metadata')
    result = {'architecture':architecture, 'file_type':int(type_field.contents()),
              'tokenizer_sha256':fingerprint(reader, 'tokenizer.'),
              'model_config_sha256':fingerprint(reader, architecture+'.'), 'tensor_count':len(tensors),
              'tensor_types':dict(sorted(types.items()))}
    del reader
    gc.collect()
    return result, tensors


def main():
    if os.geteuid() != 0:
        raise RuntimeError('unexpected user')
    conversion.secure(ROOT, directory=True)
    group, _ = conversion.limits()
    if sys.argv[1:] == ['--baseline-only']:
        summary = {}
        for role, (digest, size) in conversion.EXPECTED.items():
            path = conversion.CACHE/(digest+'.gguf')
            if conversion.secure(path).st_size != size or conversion.sha(path) != digest:
                raise RuntimeError('original identity changed')
            summary[role], _ = inspect(path)
        print(json.dumps(summary, sort_keys=True, separators=(',', ':')))
        return
    if sys.argv[1:]:
        raise RuntimeError('unsupported argument')
    conversion.secure(OUTPUT, directory=True)
    progress_path = ROOT/'progress-quantize-v1.json'
    conversion.secure(progress_path)
    progress = json.loads(progress_path.read_text(encoding='ascii'))
    if progress.get('phase') != 'complete' or not progress.get('originals_unchanged'):
        raise RuntimeError('conversion did not complete')
    by_id = {(row['role'], row['format']):row for row in progress['runs']}
    if len(by_id) != 6:
        raise RuntimeError('unexpected conversion inventory')
    destination = ROOT/'inspection-v1.json'
    if destination.exists():
        raise RuntimeError('inspection already exists')
    result = {'phase':'inspection', 'real_mail':False, 'roles':{}}
    for role, (digest, size) in conversion.EXPECTED.items():
        original = conversion.CACHE/(digest+'.gguf')
        if conversion.secure(original).st_size != size or conversion.sha(original) != digest:
            raise RuntimeError('original identity changed')
        baseline, tensor_map = inspect(original)
        variants = {}
        for kind, file_type in TYPES.items():
            row = by_id[(role, kind)]
            path = OUTPUT/(role+'-'+kind+'.gguf')
            if conversion.secure(path).st_size != row['size_bytes'] or conversion.sha(path) != row['sha256']:
                raise RuntimeError('candidate identity changed')
            observed, tensors = inspect(path)
            if (tensors != tensor_map or observed['architecture'] != baseline['architecture']
                    or observed['tokenizer_sha256'] != baseline['tokenizer_sha256']
                    or observed['model_config_sha256'] != baseline['model_config_sha256']
                    or observed['file_type'] != file_type):
                raise RuntimeError('candidate structural mismatch')
            expected_tensor = 'Q8_0' if kind == 'Q8_0' else 'Q4_K'
            if observed['tensor_types'].get(expected_tensor, 0) == 0:
                raise RuntimeError('quantized tensor type missing')
            variants[kind] = observed
        result['roles'][role] = {'baseline':baseline, 'variants':variants}
    result['memory_peak_bytes'] = int((group/'memory.peak').read_text(encoding='ascii'))
    result['phase'] = 'complete'
    with destination.open('x', encoding='ascii') as out:
        json.dump(result, out, sort_keys=True, separators=(',', ':'))
        out.flush()
        os.fsync(out.fileno())
    print('PASS: model structures and tokenizer metadata match across six candidates')


if __name__ == '__main__':
    main()
