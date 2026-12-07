#!/usr/bin/env python3
"""Build paired private/default diagnostic binaries without running inference."""
import hashlib
import contextlib
import io
import json
import os
import stat
import types
from pathlib import Path
import bounded_child
import build_binding
import build_inputs
import offline_registry
import private_prepare
import private_records
import protected_inputs
import stage_gate

ROOT = Path('/root/fdec313-q5-adaptive-v2-20261207')
WORK = ROOT / 'private-build-v1'
UNIT = 'fdec313-private-build-v1'
TOOLCHAIN = Path('/root/fdec-linux-build-20261204/rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin')
CARGO = TOOLCHAIN / 'cargo'
RUSTC = TOOLCHAIN / 'rustc'
CARGO_SHA = 'ff3022fcbd13b08434ea7afde9a0ef9d5b3f5c17b5fc7a40031be3ee000a6a24'
RUSTC_SHA = '3690cc576ede140504698405d5d8fa3826aaadbe71699c6c4ed0a565d6f493e2'
LLAMA = Path('/root/fdec-linux-build-20261204/llama')
LLAMA_REVISION = '29b52d398b294509746ec0a3f28948a3107c0213'
LLAMA_VERIFIER_SHA = 'fc7f3afb47fb4bea63b8820c4b8fbaf09511152693ccb960cd2fbcc23bbf24ae'
CARGO_LOCK_SHA = '337cba9d6ff4f3ed3f5db0047b3acfd509c1a049e8d99ce4e2561762fe810bc5'
REGISTRY = Path('/root/fdec-linux-build-20261204/cargo/registry')
FEATURES = 'llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,synthetic-fixtures'


def sha(path):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) & 0o022 or path.resolve(strict=True) != path):
        raise RuntimeError('invalid build file')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        before = os.fstat(file.fileno())
        digest = hashlib.file_digest(file, 'sha256').hexdigest()
        after = os.fstat(file.fileno())
    identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_nlink)
    if identity(info) != identity(before) or identity(before) != identity(after):
        raise RuntimeError('build file changed')
    return digest


def read_source(script, expected):
    info = script.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
            or script.resolve(strict=True) != script):
        raise RuntimeError('invalid native verifier')
    fd = os.open(script, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        before = os.fstat(file.fileno())
        data = file.read()
        after = os.fstat(file.fileno())
    identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_nlink)
    if identity(info) != identity(before) or identity(before) != identity(after) or hashlib.sha256(data).hexdigest() != expected:
        raise RuntimeError('source file identity differs')
    return data


def verify_llama():
    script = ROOT / 'source/Tasks/items/ai/FDEC-267-private-quantized-model-comparison/evidence/verify_llama_source.py'
    data = read_source(script, LLAMA_VERIFIER_SHA)
    module = types.ModuleType('fdec313_pinned_llama_verifier')
    module.__file__ = str(script)
    exec(compile(data, str(script), 'exec'), module.__dict__)
    if module.SOURCE != LLAMA or module.REVISION != LLAMA_REVISION:
        raise RuntimeError('native verifier contract differs')
    def traversal_error(error):
        raise error
    for parent, directories, files in os.walk(LLAMA, followlinks=False, onerror=traversal_error):
        if Path(parent) == LLAMA and '.git' in directories:
            directories.remove('.git')
        for name in directories + files:
            path = Path(parent) / name
            item = path.lstat()
            if (item.st_uid != 0 or stat.S_IMODE(item.st_mode) & 0o022 or path.resolve(strict=True) != path
                    or not (stat.S_ISDIR(item.st_mode) or (stat.S_ISREG(item.st_mode) and item.st_nlink == 1))):
                raise RuntimeError('invalid native source object')
    with contextlib.redirect_stdout(io.StringIO()):
        module.main()


def check_tools():
    if sha(CARGO) != CARGO_SHA or sha(RUSTC) != RUSTC_SHA:
        raise RuntimeError('toolchain identity differs')
    verify_llama()
    result = {}
    for name in ('cc', 'c++', 'cmake', 'gmake', 'ar', 'ld', 'git'):
        path = (Path('/usr/bin') / name).resolve(strict=True)
        result[name] = {'path': str(path), 'sha256': sha(path)}
    return result


def check_cargo_configs(cargo_home):
    for parent in (Path('/'), Path('/root'), ROOT, ROOT / 'source', cargo_home):
        for name in ('config', 'config.toml'):
            if os.path.lexists(parent / '.cargo' / name):
                raise RuntimeError('unexpected Cargo config')
    for name in ('config', 'config.toml'):
        if os.path.lexists(cargo_home / name):
            raise RuntimeError('unexpected Cargo home config')


def environment(target, mode):
    if mode not in ('default', 'private'):
        raise ValueError('invalid build mode')
    env = {'PATH': str(TOOLCHAIN) + ':/usr/bin:/bin', 'HOME': '/root', 'LC_ALL': 'C.UTF-8',
           'CARGO_HOME': str(WORK / ('cargo-' + mode)),
           'RUSTUP_HOME': '/root/fdec-linux-build-20261204/rustup',
           'CARGO_TARGET_DIR': str(target), 'FDEC_LLAMA_CPP_DIR': str(LLAMA),
           'CMAKE_BUILD_PARALLEL_LEVEL': '2', 'CARGO_BUILD_JOBS': '2',
           'CARGO_NET_OFFLINE': 'true', 'TMPDIR': str(WORK / 'tmp'),
           'PYTHONPYCACHEPREFIX': str(WORK / 'python-cache'), 'PYTHONDONTWRITEBYTECODE': '1'}
    if mode == 'private':
        env['FDEC_PRIVATE_SHARED_GUARD_FILE'] = str(private_prepare.DESTINATION / 'guard-list.txt')
    return env


def validate_configuration(cache, flags):
    required = (('FDEC_AVX2', 'ON'), ('FDEC_SHARED_LORA', 'ON'), ('FDEC_SHARED_TEST_COUNTERS', 'ON'),
                ('FDEC_SMALL_CPU_UBATCH', 'ON'), ('FDEC_CPU_Q8_KV_CACHE', 'OFF'),
                ('GGML_CUDA', 'OFF'), ('GGML_METAL', 'OFF'), ('GGML_VULKAN', 'OFF'))
    if any(cache.count(name + ':BOOL=' + value + '\n') != 1 for name, value in required):
        raise RuntimeError('native configuration differs')
    fixed = ('FDEC_VULKAN:UNINITIALIZED=OFF\n', 'CMAKE_C_COMPILER:FILEPATH=/usr/bin/cc\n',
             'CMAKE_CXX_COMPILER:FILEPATH=/usr/bin/c++\n', 'CMAKE_MAKE_PROGRAM:FILEPATH=/usr/bin/gmake\n')
    defines = ('-DFDEC_SMALL_CPU_UBATCH=1', '-DFDEC_SHARED_LORA=1', '-DFDEC_SHARED_TEST_COUNTERS=1')
    if (any(cache.count(value) != 1 for value in fixed)
            or any(value not in flags for value in defines) or '-DFDEC_CPU_Q8_KV_CACHE=1' in flags):
        raise RuntimeError('native compile flags differ')


def configuration(target):
    caches = list((target / 'release/build').glob('fdemailclassifier-core-*/out/fdec-native-build/CMakeCache.txt'))
    if len(caches) != 1:
        raise RuntimeError('ambiguous native configuration')
    cache = caches[0]
    flags = cache.parent / 'CMakeFiles/fdec_native.dir/flags.make'
    cache_sha, flags_sha = sha(cache), sha(flags)
    validate_configuration(cache.read_text(encoding='utf-8'), flags.read_text(encoding='utf-8'))
    if sha(cache) != cache_sha or sha(flags) != flags_sha:
        raise RuntimeError('native configuration changed')
    return {'cache': str(cache), 'cache_sha256': cache_sha, 'flags': str(flags), 'flags_sha256': flags_sha}


def find_binary(target):
    binaries = [path for path in (target / 'release/deps').glob('fdemailclassifier_core-*')
                if path.is_file() and path.stat().st_mode & 0o111]
    if len(binaries) != 1:
        raise RuntimeError('ambiguous diagnostic binary')
    return binaries[0]


def identities():
    selected = protected_inputs.Q5 / 'selected'
    metadata = json.loads(protected_inputs.read_private(selected / 'metadata.json'), object_pairs_hook=private_records.unique_object)
    manifest = json.loads(protected_inputs.read_private(selected / 'manifest.bin'), object_pairs_hook=private_records.unique_object)
    def adapter(name):
        rows = [row for row in manifest['files'] if row.get('path') == name]
        if len(rows) != 1:
            raise RuntimeError('ambiguous adapter')
        return rows[0]['sha256'].encode('ascii')
    return [metadata['q5_sha256'].encode('ascii'), adapter('providers/833_step650/adapter-f16.gguf'),
            adapter('providers/1234_step960/adapter-f16.gguf')]


def save(path, record):
    private_prepare.save(path, json.dumps(record, sort_keys=True, separators=(',', ':')).encode('ascii'))
    private_prepare.sync_directory(path.parent)


def resource_evidence():
    group = Path('/sys/fs/cgroup/system.slice') / (UNIT + '.service')
    fields = {}
    for line in (group / 'memory.events').read_text(encoding='ascii').splitlines():
        key, value = line.split()
        if key in fields:
            raise RuntimeError('duplicate cgroup event')
        fields[key] = int(value)
    if any(fields.get(key) != 0 for key in ('oom', 'oom_kill', 'max')):
        raise RuntimeError('cgroup resource failure')
    peak = int((group / 'memory.peak').read_text(encoding='ascii'))
    if peak <= 0:
        raise RuntimeError('invalid cgroup peak')
    return {'memory_events': fields, 'cgroup_peak_bytes': peak}


def main(nonce, manifest, invocation):
    private_prepare.check_isolation(UNIT)
    gate_data = protected_inputs.read_private(ROOT / (UNIT + '-gate.json'))
    if stage_gate.validate(gate_data, UNIT, os.getpid(), nonce, manifest) != invocation:
        raise RuntimeError('build gate differs')
    if os.path.lexists(WORK):
        raise RuntimeError('partial build requires reconciliation')
    before = build_inputs.verify()
    tools = check_tools()
    selected = identities()
    WORK.mkdir(mode=0o700, exist_ok=False)
    private_prepare.private_directory(WORK)
    (WORK / 'tmp').mkdir(mode=0o700)
    builds = {}
    command = [str(CARGO), 'test', '--offline', '--locked', '--release', '-p', 'fdemailclassifier-core',
               '--features', FEATURES, '--lib', '--no-run']
    for mode in ('default', 'private'):
        target = WORK / ('target-' + mode)
        target.mkdir(mode=0o700)
        cargo_home = WORK / ('cargo-' + mode)
        lock_data = read_source(ROOT / 'source' / 'Cargo.lock', CARGO_LOCK_SHA)
        registry = offline_registry.stage(lock_data, REGISTRY, cargo_home)
        if mode == 'private' and registry != builds['default']['registry']:
            raise RuntimeError('offline registry changed between builds')
        check_cargo_configs(cargo_home)
        log = WORK / (mode + '-build.log')
        try:
            metrics = bounded_child.run(command, environment(target, mode), ROOT / 'source', log, 1200)
        except BaseException:
            save(WORK / (mode + '-failure.json'), {'schema': 'fdec313-private-build-failure/v1',
                                                    'mode': mode, 'phase': 'child-unconfirmed'})
            raise
        save(WORK / (mode + '-child.json'), {'schema': 'fdec313-build-child/v1', 'mode': mode, **metrics})
        if metrics['outcome'] != 'success' or metrics['returncode'] != 0:
            raise RuntimeError('diagnostic build failed or timed out')
        binary = find_binary(target)
        binary_sha = sha(binary)
        native = configuration(target)
        if mode == 'default':
            if build_inputs.verify() != before:
                raise RuntimeError('private build inputs changed')
            if check_tools() != tools:
                raise RuntimeError('system build tools changed')
        builds[mode] = {'binary': str(binary), 'sha256': binary_sha, 'native': native,
                        'log_sha256': sha(log), 'metrics': metrics, 'registry': registry}
    default_data = protected_inputs.read_private(Path(builds['default']['binary']))
    private_data = protected_inputs.read_private(Path(builds['private']['binary']))
    build_binding.verify(default_data, private_data, selected)
    for mode, data in (('default', default_data), ('private', private_data)):
        if hashlib.sha256(data).hexdigest() != builds[mode]['sha256'] or sha(Path(builds[mode]['binary'])) != builds[mode]['sha256']:
            raise RuntimeError('diagnostic binary changed')
    if build_inputs.verify() != before:
        raise RuntimeError('private build inputs changed at completion')
    if check_tools() != tools:
        raise RuntimeError('system build tools changed')
    proof = {'schema': 'fdec313-private-build/v1', 'phase': 'complete', 'inputs': before,
             'builds': builds, 'features': FEATURES, 'llama_revision': LLAMA_REVISION,
             'system_tools': tools, 'resources': resource_evidence()}
    save(WORK / 'build.json', proof)
    return hashlib.sha256(protected_inputs.read_private(WORK / 'build.json')).hexdigest()
