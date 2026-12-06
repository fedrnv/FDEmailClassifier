#!/usr/bin/env python3
"""Create two deterministic nonzero LoRA adapters for the random GGUF fixture."""
import hashlib
import json
import os
import resource
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path('/root/fdec283-adapter-20261206')
UPSTREAM = Path('/root/fdec-linux-build-20261204/llama')
VERIFIER = Path('/root/fdec272-release-20261205/source/Tasks/items/ai/FDEC-267-private-quantized-model-comparison/evidence/verify_llama_source.py')
MODEL = Path('/root/fdec-linux-build-20261204/random-qwen.gguf')


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    if os.geteuid() != 0 or sys.version_info[:2] != (3, 13):
        raise RuntimeError('private technical environment required')
    info = ROOT.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700:
        raise RuntimeError('private workspace missing')
    if sha(MODEL) != '734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6':
        raise RuntimeError('technical base identity mismatch')
    expected_verifier = 'ba4b7e4d850b2661cfe15ed27178ee8b59bf0d2d6d52fd6a7c611ed2ea9658a3'
    if hashlib.sha256(VERIFIER.read_bytes().replace(b'\r\n', b'\n')).hexdigest() != expected_verifier:
        raise RuntimeError('upstream verifier mismatch')
    subprocess.run(['/usr/bin/env', '-i', 'PATH=/usr/bin:/bin', 'LC_ALL=C.UTF-8', '/usr/bin/python3',
                    '-I', '-B', str(VERIFIER)], stdin=subprocess.DEVNULL, check=True)
    cleaner = ROOT/'clean_gguf.py'
    if sha(cleaner) != '62486e74e3ab53a5b16178b00fd496603d50d88ee4941050be8e464cdcf8f317':
        raise RuntimeError('clean package verifier mismatch')
    subprocess.run(['/usr/bin/python3', '-I', '-B', str(cleaner), 'verify'], stdin=subprocess.DEVNULL, check=True)
    clean = ROOT/'gguf-py-clean-v1'
    sys.path.insert(0, str(clean))
    import gguf
    import numpy as np
    if not Path(gguf.__file__).resolve().is_relative_to(clean):
        raise RuntimeError('unexpected GGUF writer')
    folder = ROOT/'technical-adapters-v2'
    folder.mkdir(mode=0o700)
    records = {}
    for role, seed in (('833', 104729), ('1234', 104759)):
        path = folder/('adapter-'+role+'.gguf')
        rng = np.random.default_rng(seed)
        a = rng.normal(0.0, 0.2, (2, 32)).astype(np.float32)
        b = rng.normal(0.0, 0.2, (32, 2)).astype(np.float32)
        writer = gguf.GGUFWriter(path, 'qwen3')
        writer.add_type('adapter')
        writer.add_string('adapter.type', 'lora')
        writer.add_float32('adapter.lora.alpha', 2.0)
        writer.add_tensor('blk.0.attn_q.weight.lora_a', a)
        writer.add_tensor('blk.0.attn_q.weight.lora_b', b)
        writer.write_header_to_file(); writer.write_kv_data_to_file(); writer.write_tensors_to_file(); writer.close()
        os.chmod(path, 0o600)
        records[role] = {'sha256': sha(path), 'size': path.stat().st_size}
    if records['833']['sha256'] == records['1234']['sha256']:
        raise RuntimeError('technical adapters not distinct')
    path = ROOT/'technical-adapters-v2.json'
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as f:
        json.dump({'phase': 'complete', 'model_sha256': sha(MODEL), 'adapters': records}, f, sort_keys=True)
    print('Created two nonzero technical adapters for the random model.')


if __name__ == '__main__':
    main()
