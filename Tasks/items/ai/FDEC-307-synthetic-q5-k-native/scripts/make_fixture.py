#!/usr/bin/env python3
"""Expand a public random F16 model and inspect its private Q5_K derivative."""
import collections
import errno
import fcntl
import hashlib
import json
import os
import resource
import socket
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path('/root/fdec307-q5k-20261206-v2')
SOURCE = Path('/root/fdec-linux-build-20261204/random-qwen.gguf')
SOURCE_SHA = '734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6'
LLAMA = Path('/root/fdec-linux-build-20261204/llama')
CLEANER = Path('/root/fdec283-adapter-20261206/clean_gguf.py')
CLEANER_SHA = '62486e74e3ab53a5b16178b00fd496603d50d88ee4941050be8e464cdcf8f317'
CLEAN = Path('/root/fdec283-adapter-20261206/gguf-py-clean-v1')
SITE = Path('/root/fdec267-quantization-20261205/venv/lib/python3.13/site-packages')
NUMPY_TREES = {'numpy':'d23b3ff4af0ed4ee0b57b45d58310b9b984e1320bc16569262ba21d37af90658',
               'numpy.libs':'3791a1db5574b73cf5692581bf5d4e42d6a88e2a887acf5dd32e4bde9e65ccef'}
BIN = Path('/root/fdec267-quantization-20261205/build-v2/bin')
TOOLS = {
    'llama-quantize': '802f664aad55a12582d6d3796b7a1611bed79fe63513b2f551d5c1eb88b74fcc',
    'libllama-quantize-impl.so': '38c23bfe48405823db91f575f458ca214ca51bb72efb260f123d9dae295c02c3',
    'libllama-common.so.1': 'a9aa1a1d9d863cc7fa5512b43334edec0e861add2eeeb510dcd6b9215fb9564f',
    'libllama.so.1': '501622885ff35e0a8cf8e47ef19bd0232c3fa746d1a79d25ec247f1ff389430b',
    'libggml-base.so.1': '0c96ff3362b75ffb31e0001ce04d5fd2d5eab0b28e720cc4e6d90598d63e107f',
    'libggml.so.1': 'f7db22d07cae8336358ef22e145091d2b07656189dd6399f1ac38a2f422b9e02',
    'libggml-cpu.so.1': 'fcc3ad5181f7225343b4024380c57dc9a9a1b574c94e117981f5d70f8491e1e7',
}
ADAPTERS = {
    '/root/fdec292-bound-roles-20261206/technical-adapter-833-1024.gguf': '50254df4061463b9d208e618645c2e123ab792c28df35dc326a8dee804d4fca1',
    '/root/fdec292-bound-roles-20261206/technical-adapter-1234-1024.gguf': '34c08a3323105cc08549d00f0ddbe516723b1439932debf4da32556c1f812c57',
}


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def sync_path(path, directory=False):
    flags = os.O_RDONLY | os.O_NOFOLLOW
    if directory:
        flags |= os.O_DIRECTORY
    fd = os.open(path,flags)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def secure_file(path):
    info = path.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o022:
        raise RuntimeError('untrusted input file')
    current = path.parent
    while current != Path('/'):
        info = current.stat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o022:
            raise RuntimeError('untrusted input directory')
        current = current.parent


def verify_inputs():
    secure_file(SOURCE)
    if sha(SOURCE) != SOURCE_SHA:
        raise RuntimeError('random source changed')
    for name, digest in TOOLS.items():
        path = (BIN/name).resolve(strict=True)
        secure_file(path)
        if path.parent != BIN.resolve(strict=True) or sha(path) != digest:
            raise RuntimeError('quantizer tool changed')
    for name, digest in ADAPTERS.items():
        secure_file(Path(name))
        if sha(Path(name)) != digest:
            raise RuntimeError('technical adapter changed')
    secure_file(CLEANER)
    if sha(CLEANER) != CLEANER_SHA:
        raise RuntimeError('GGUF cleaner changed')
    subprocess.run(['/usr/bin/python3','-I','-B',str(CLEANER),'verify'],
                   env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8'},stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=300,check=True)
    for name, expected in NUMPY_TREES.items():
        root = SITE/name; h = hashlib.sha256()
        for path in sorted(root.rglob('*')):
            if path.is_symlink():
                raise RuntimeError('linked numpy package')
            if not path.is_file():
                continue
            secure_file(path)
            data = path.relative_to(root).as_posix().encode(); h.update(len(data).to_bytes(4,'big')); h.update(data)
            with path.open('rb') as f:
                h.update(hashlib.file_digest(f,'sha256').digest())
        if h.hexdigest() != expected:
            raise RuntimeError('numpy package changed')


def metadata(reader, prefix):
    keys = sorted(k for k in reader.fields if k.startswith(prefix))
    if not keys:
        raise RuntimeError('required metadata absent')
    h = hashlib.sha256()
    for key in keys:
        field = reader.fields[key]; name = key.encode(); h.update(len(name).to_bytes(8,'little')); h.update(name)
        for item in field.types:
            h.update(int(item).to_bytes(4,'little'))
        h.update(len(field.data).to_bytes(8,'little'))
        for index in field.data:
            value = field.parts[index].tobytes(); h.update(len(value).to_bytes(8,'little')); h.update(value)
    return h.hexdigest()


def inspect(gguf, path):
    reader = gguf.GGUFReader(path, 'r')
    if reader.get_field('general.architecture').contents() != 'qwen3':
        raise RuntimeError('wrong architecture')
    shapes, types = {}, {}
    for tensor in reader.tensors:
        if tensor.name in shapes or tensor.data_offset < 0 or tensor.data_offset + tensor.n_bytes > path.stat().st_size:
            raise RuntimeError('invalid tensor layout')
        shapes[tensor.name] = (tuple(int(x) for x in tensor.shape),int(tensor.n_elements))
        types[tensor.name] = tensor.tensor_type.name
    result = {'file_type':int(reader.get_field('general.file_type').contents()),
              'tokenizer':metadata(reader,'tokenizer.'),'config':metadata(reader,'qwen3.'),
              'shapes':shapes,'types':types}
    del reader
    return result


def main():
    os.umask(0o077); resource.setrlimit(resource.RLIMIT_CORE,(0,0)); sys.dont_write_bytecode = True
    if os.geteuid() != 0 or sys.version_info[:2] != (3,13) or sys.argv[1:]:
        raise RuntimeError('invalid invocation')
    python = Path(sys.executable).resolve(strict=True)
    if (str(python) != '/root/fdec032-candidate-linux-20261204/python/cpython-3.13.5-linux-x86_64-gnu/bin/python3.13'
            or sha(python) != '0eba26d5f04a3673ee264ca406ef286d5025da098c1a24987a8118c23d69153c'):
        raise RuntimeError('unexpected Python executable')
    info = ROOT.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077 or ROOT.resolve(strict=True) != ROOT:
        raise RuntimeError('invalid private root')
    lock = os.open(ROOT/'fixture.lock',os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    line = Path('/proc/self/cgroup').read_text().strip()
    if line != '0::/system.slice/fdec307-fixture-v2.service':
        raise RuntimeError('invalid isolation unit')
    group = Path('/sys/fs/cgroup')/line[4:]
    if int((group/'memory.max').read_text()) > 9*1024**3 or (group/'memory.swap.max').read_text().strip() != '0':
        raise RuntimeError('invalid memory limits')
    quota, period = map(int,(group/'cpu.max').read_text().split())
    if quota > 2*period or int((group/'pids.max').read_text()) > 128:
        raise RuntimeError('invalid CPU or task limits')
    if os.stat('/proc/self/ns/net').st_ino == os.stat('/proc/1/ns/net').st_ino:
        raise RuntimeError('network is not isolated')
    for family in (socket.AF_INET,socket.AF_INET6,socket.AF_UNIX,socket.AF_NETLINK,socket.AF_PACKET):
        for kind in (socket.SOCK_STREAM,socket.SOCK_DGRAM):
            try:
                sock = socket.socket(family,kind)
            except OSError as exc:
                if exc.errno not in (errno.EPERM,errno.EACCES,errno.EAFNOSUPPORT):
                    raise
            else:
                sock.close()
                raise RuntimeError('socket allowed')
    for descriptor in Path('/proc/self/fd').iterdir():
        try:
            if stat.S_ISSOCK(descriptor.stat().st_mode):
                raise RuntimeError('inherited socket')
        except FileNotFoundError:
            pass
    verify_inputs()
    import numpy as np
    if np.__version__ != '2.5.5' or not Path(np.__file__).resolve().is_relative_to(SITE/'numpy'):
        raise RuntimeError('unexpected numpy')
    sys.path.insert(0,str(CLEAN))
    import gguf
    if not Path(gguf.__file__).resolve().is_relative_to(CLEAN):
        raise RuntimeError('unexpected GGUF package')
    wide, q5 = ROOT/'random-f16-wide.gguf', ROOT/'random-q5k-wide.gguf'
    if any(os.path.lexists(p) for p in (wide,q5,ROOT/'fixture.json',ROOT/'quantizer.log',ROOT/'fixture-attempt.json')):
        raise RuntimeError('existing attempt requires reconciliation')
    with (ROOT/'fixture-attempt.json').open('x',encoding='utf-8') as f:
        json.dump({'phase':'started','unit':'fdec307-fixture-v2'},f); f.flush(); os.fsync(f.fileno())
    for path in (wide,q5):
        fd = os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
        os.close(fd)
    sync_path(ROOT,True)
    reader = gguf.GGUFReader(SOURCE)
    if any(t.tensor_type.name not in ('F16','F32') for t in reader.tensors):
        raise RuntimeError('source is not F16/F32')
    writer = gguf.GGUFWriter(wide,'qwen3',use_temp_file=True)
    scaled = {'qwen3.embedding_length','qwen3.feed_forward_length','qwen3.attention.key_length','qwen3.attention.value_length'}
    for name, field in reader.fields.items():
        if name.startswith('GGUF.') or name == 'general.architecture':
            continue
        value = field.contents()
        if name in scaled:
            value *= 32
        subtype = field.types[1] if len(field.types) > 1 else None
        writer.add_key_value(name,value,field.types[0],subtype)
    for tensor in reader.tensors:
        data = tensor.data
        if data.ndim == 1:
            expanded = np.tile(data,32)
        elif tensor.name == 'token_embd.weight':
            expanded = np.tile(data,(1,32))
        else:
            expanded = np.tile(data,(32,32))
        writer.add_tensor(tensor.name,expanded,raw_dtype=tensor.tensor_type)
    writer.write_header_to_file(); writer.write_kv_data_to_file(); writer.write_tensors_to_file(); writer.close()
    sync_path(wide)
    del reader, writer
    wide_sha = sha(wide)
    # Independently re-read and compare every expanded tensor and changed
    # architecture field to the exact original random source.
    original_reader = gguf.GGUFReader(SOURCE)
    wide_reader = gguf.GGUFReader(wide)
    if metadata(original_reader,'tokenizer.') != metadata(wide_reader,'tokenizer.'):
        raise RuntimeError('expanded tokenizer changed')
    original_fields = {k for k in original_reader.fields if k.startswith('qwen3.')}
    if original_fields != {k for k in wide_reader.fields if k.startswith('qwen3.')}:
        raise RuntimeError('expanded architecture fields changed')
    for key in original_fields:
        left, right = original_reader.fields[key], wide_reader.fields[key]
        expected = left.contents() * 32 if key in scaled else left.contents()
        if left.types != right.types or not np.array_equal(expected,right.contents()):
            raise RuntimeError('expanded architecture value changed')
    originals = {t.name:t for t in original_reader.tensors}
    copies = {t.name:t for t in wide_reader.tensors}
    if len(originals) != len(original_reader.tensors) or set(originals) != set(copies):
        raise RuntimeError('expanded tensor inventory changed')
    for name, tensor in originals.items():
        data = tensor.data
        expected = np.tile(data,32 if data.ndim == 1 else (1,32) if name == 'token_embd.weight' else (32,32))
        if copies[name].tensor_type != tensor.tensor_type or not np.array_equal(expected,copies[name].data):
            raise RuntimeError('expanded tensor values changed')
    del original_reader, wide_reader, originals, copies, expected
    baseline = inspect(gguf,wide)
    if any(kind not in ('F16','F32') for kind in baseline['types'].values()):
        raise RuntimeError('wide source is not F16/F32')
    with (ROOT/'quantizer.log').open('xb') as log:
        subprocess.run([str(BIN/'llama-quantize'),str(wide),str(q5),'Q5_K_M','2'],cwd=BIN,
                       stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
                       env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8'},timeout=1200,check=True)
    sync_path(q5)
    observed = inspect(gguf,q5); q5_sha = sha(q5)
    if observed['file_type'] != 17 or any(baseline[k] != observed[k] for k in ('tokenizer','config','shapes')):
        raise RuntimeError('Q5 metadata or shape changed')
    counts = dict(collections.Counter(observed['types'].values()))
    if counts.get('Q5_K',0) < 1:
        raise RuntimeError('no Q5_K tensors')
    if not any(observed['types'].get(name) == 'Q5_K' for name in ('blk.0.ffn_gate.weight','blk.0.ffn_up.weight','blk.0.ffn_down.weight','blk.0.attn_q.weight')):
        raise RuntimeError('no inspected Q5_K inference matrix')
    if sha(wide) != wide_sha or sha(q5) != q5_sha:
        raise RuntimeError('generated model changed')
    verify_inputs()
    for name, module in sys.modules.items():
        if name == 'gguf' or name.startswith('gguf.'):
            if not getattr(module,'__file__',None) or not Path(module.__file__).resolve().is_relative_to(CLEAN):
                raise RuntimeError('unexpected GGUF module')
        if name == 'numpy' or name.startswith('numpy.'):
            if getattr(module,'__file__',None) and not Path(module.__file__).resolve().is_relative_to(SITE/'numpy'):
                raise RuntimeError('unexpected numpy module')
    events = dict(item.split() for item in (group/'memory.events').read_text().splitlines())
    if any(events.get(k) != '0' for k in ('max','oom','oom_kill')):
        raise RuntimeError('resource event')
    report = {'schema':'fdec307-fixture/v1','phase':'complete','source_sha256':SOURCE_SHA,
              'wide_sha256':wide_sha,'q5_sha256':q5_sha,'wide_bytes':wide.stat().st_size,
              'q5_bytes':q5.stat().st_size,'q5_types':counts,'q5_matrix_names':sorted(name for name,kind in observed['types'].items() if kind == 'Q5_K'),
              'shape_tokenizer_config_match':True,'memory_events':events}
    with (ROOT/'fixture.json').open('x',encoding='utf-8') as f:
        json.dump(report,f,sort_keys=True); f.write('\n'); f.flush(); os.fsync(f.fileno())
    sync_path(ROOT,True)
    print('Synthetic F16 and Q5_K fixture verified.')


if __name__ == '__main__':
    main()
