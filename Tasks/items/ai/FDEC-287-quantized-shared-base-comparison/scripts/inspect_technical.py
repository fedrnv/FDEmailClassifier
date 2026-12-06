#!/usr/bin/env python3
"""Check only random technical GGUF metadata and tensor structures."""
import collections
import hashlib
import json
import os
import resource
import stat
import subprocess
import sys
import types
from pathlib import Path

ROOT = Path('/root/fdec287-shared-quantized-20261206')
COMMON_SHA = 'd485aa7c0f71526fbd2785023c903205af73f4dabab1c0c0a52c5b65d458de34'
RANDOM = Path('/root/fdec-linux-build-20261204/random-qwen.gguf')
RANDOM_SHA = '734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6'
CLEANER_SHA = '62486e74e3ab53a5b16178b00fd496603d50d88ee4941050be8e464cdcf8f317'


def load_common():
    for path in (Path('/root'), ROOT):
        info = path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700 or path.resolve(strict=True) != path:
            raise RuntimeError('invalid private bootstrap directory')
    path = ROOT/'common.py'
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077 or info.st_size > 65536:
            raise RuntimeError('invalid private bootstrap file')
        data = source.read(65537)
    if len(data) != info.st_size or hashlib.sha256(data).hexdigest() != COMMON_SHA:
        raise RuntimeError('private bootstrap changed')
    loaded = types.ModuleType('fdec287_common'); loaded.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), loaded.__dict__)
    return loaded


common = load_common()


def metadata(reader, prefix):
    keys = sorted(key for key in reader.fields if key.startswith(prefix))
    if not keys:
        raise RuntimeError('required metadata missing')
    digest = hashlib.sha256()
    for key in keys:
        field = reader.fields[key]
        name = key.encode('utf-8'); digest.update(len(name).to_bytes(8,'little')); digest.update(name)
        for item in field.types:
            digest.update(int(item).to_bytes(4,'little'))
        digest.update(len(field.data).to_bytes(8,'little'))
        for index in field.data:
            data = field.parts[index].tobytes(); digest.update(len(data).to_bytes(8,'little')); digest.update(data)
    return digest.hexdigest()


def inspect(gguf, path):
    reader = gguf.GGUFReader(path, 'r')
    arch, kind = reader.get_field('general.architecture'), reader.get_field('general.file_type')
    if arch is None or kind is None or arch.contents() != 'qwen3':
        raise RuntimeError('technical metadata mismatch')
    tensors, counts = {}, collections.Counter()
    for tensor in reader.tensors:
        if tensor.name in tensors or tensor.data_offset < 0 or tensor.data_offset + tensor.n_bytes > path.stat().st_size:
            raise RuntimeError('invalid technical tensor')
        tensors[tensor.name] = (tuple(int(x) for x in tensor.shape), int(tensor.n_elements))
        counts[tensor.tensor_type.name] += 1
    result = {'file_type':int(kind.contents()), 'tokenizer':metadata(reader,'tokenizer.'),
              'config':metadata(reader,'qwen3.'), 'tensors':tensors, 'types':dict(counts)}
    del reader
    return result


def main():
    os.umask(0o077); resource.setrlimit(resource.RLIMIT_CORE, (0,0))
    if os.geteuid() != 0 or sys.version_info[:2] != (3,13) or sys.argv[1:]:
        raise RuntimeError('invalid inspection invocation')
    group = common.isolation('fdec287-technical-inspect-v1')
    proof = ROOT/'technical-quantization.json'; common.private(proof)
    report = json.loads(proof.read_bytes())
    if report.get('phase') != 'complete' or report.get('source_sha256') != RANDOM_SHA or common.sha(RANDOM) != RANDOM_SHA:
        raise RuntimeError('technical source evidence mismatch')
    cleaner = common.LEGACY/'clean_gguf.py'
    if common.sha(cleaner) != CLEANER_SHA:
        raise RuntimeError('GGUF package verifier changed')
    subprocess.run(['/usr/bin/python3','-I','-B',str(cleaner),'verify'], stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8'}, timeout=120, check=True)
    clean = common.LEGACY/'gguf-py-clean-v1'
    sys.path.insert(0,str(clean)); import gguf
    if not Path(gguf.__file__).resolve().is_relative_to(clean):
        raise RuntimeError('unexpected GGUF package')
    baseline = inspect(gguf, RANDOM)
    summaries = {}
    for name, file_type in (('Q8_0',7),('Q4_K_M',15)):
        path = ROOT/('random-'+name+'.gguf'); info = common.private(path)
        expected = report['outputs'][name]
        if info.st_size != expected['size'] or common.sha(path) != expected['sha256']:
            raise RuntimeError('technical candidate changed')
        candidate = inspect(gguf,path)
        if candidate['file_type'] != file_type or any(candidate[k] != baseline[k] for k in ('tokenizer','config','tensors')):
            raise RuntimeError('technical structure mismatch')
        if not any(k.startswith('Q') and count > 0 for k,count in candidate['types'].items()):
            raise RuntimeError('technical model was not quantized')
        summaries[name] = {'sha256':expected['sha256'],'size':expected['size'],'types':candidate['types']}
    events = {k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
    if any(events.get(k,-1) != 0 for k in ('oom','oom_kill','max')):
        raise RuntimeError('technical inspection resource failure')
    if common.sha(cleaner) != CLEANER_SHA or common.sha(RANDOM) != RANDOM_SHA:
        raise RuntimeError('technical input changed')
    common.save(ROOT/'technical-inspection.json', {'phase':'complete','source_sha256':RANDOM_SHA,
                'candidates':summaries,'memory_events':events})
    print('Technical GGUF metadata inspected.')


if __name__ == '__main__':
    main()
