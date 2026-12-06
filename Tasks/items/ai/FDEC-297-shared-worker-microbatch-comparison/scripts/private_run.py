#!/usr/bin/env python3
"""Build and exercise an isolated private shared-worker comparison."""
import hashlib
import json
import os
import resource
import shutil
import signal
import stat
import subprocess
import sys
import time
import types
from pathlib import Path

ROOT = Path('/root/fdec297-microbatch-shared-20261206-v2')
OLD = Path('/root/fdec291-private-q8-guard-20261206')
TEST = 'models::selected::tests::shared_binding_tests::quantized_native_tests::fdec297_selected_q8_microbatch_probe'
TECH = 'inference::native::shared_tests::shared_contexts_preserve_long_input_and_noncausal_fallback'
PREPARE_SHA = 'af8339add2566a3ea6783135bfbb0ba7962398c28ed32e887051a192fe61c75a'
MODES = ('prepare','build','default','baseline','small')
TECHNICAL = {
    'FDEC_TEST_GGUF':('/root/fdec-linux-build-20261204/random-qwen.gguf',15676512,'734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6'),
    'FDEC_TEST_NONCAUSAL_GGUF':('/root/fdec282-microbatch-20261205/random-qwen-noncausal.gguf',15676544,'7b22fae0c04211255b8d7db3fcc7665eafd0bebf1e275a04263f358ab13abe3f'),
    'FDEC_TEST_LORA_833':('/root/fdec283-adapter-20261206/technical-adapters-v1/adapter-833.gguf',832,'17cf25ee018168a3db7ea4b8d0fb0db45963840a901e9f59037beb03b51234c3'),
    'FDEC_TEST_LORA_1234':('/root/fdec283-adapter-20261206/technical-adapters-v1/adapter-1234.gguf',832,'ef3ce71273e3c9e45ebcdb778a6bd6fd2dfc1f2e403fabe9481dbe3bdf088f45'),
}


def load_prepare():
    path = ROOT/'private_prepare.py'
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) & 0o077:
        raise RuntimeError('invalid preparation helper')
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != PREPARE_SHA:
        raise RuntimeError('preparation helper changed')
    module = types.ModuleType('fdec297_prepare')
    module.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), module.__dict__)
    return module


def save(path, data):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as file:
        json.dump(data, file, sort_keys=True, separators=(',', ':'))
        file.flush()
        os.fsync(file.fileno())


def run(command, environment, cwd, log, timeout):
    fd = os.open(log, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as output:
        child = subprocess.Popen(command, cwd=cwd, env=environment, stdin=subprocess.DEVNULL,
                                 stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            code = child.wait(timeout=timeout)
        except BaseException:
            os.killpg(child.pid, signal.SIGKILL)
            child.wait()
            raise
        output.flush()
        os.fsync(output.fileno())
    if code != 0:
        raise RuntimeError('child failed; inspect retained private log')


def events(group):
    result = {k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
    if any(result.get(key, -1) != 0 for key in ('oom', 'oom_kill', 'max')):
        raise RuntimeError('resource failure')
    return result


def baseline(prep):
    prep.private(ROOT/'preparation.json')
    record = json.loads((ROOT/'preparation.json').read_bytes())
    if record.get('schema') != 'fdec297-preparation/v1' or record.get('phase') != 'complete':
        raise RuntimeError('preparation incomplete')
    if prep.verify() != record['inputs']:
        raise RuntimeError('preparation inputs changed')
    return record['inputs']


def technical_inputs():
    for path, size, digest in TECHNICAL.values():
        path = Path(path)
        if path.resolve(strict=True) != path:
            raise RuntimeError('linked technical fixture path')
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        with os.fdopen(fd, 'rb') as file:
            info = os.fstat(file.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0
                    or stat.S_IMODE(info.st_mode) & 0o022 or info.st_size != size
                    or hashlib.file_digest(file, 'sha256').hexdigest() != digest):
                raise RuntimeError('technical fixture identity mismatch')


def require_prior(prep, mode):
    manifest = ROOT/'code-sha256.json'
    prep.private(manifest)
    code = prep.sha(manifest)
    entries = json.loads(manifest.read_bytes())
    for name in ('controller.py','private_prepare.py','private_run.py','worker_probe.rs'):
        path = ROOT/name
        prep.private(path)
        if prep.sha(path) != entries.get(name):
            raise RuntimeError('diagnostic code changed')
    for earlier in MODES[:MODES.index(mode)]:
        result = ROOT/('preparation.json' if earlier == 'prepare' else
                       'build-attestation.json' if earlier == 'build' else earlier+'-case.json')
        proof = ROOT/(earlier+'-terminal.json')
        prep.private(proof)
        prep.private(result)
        record = json.loads(proof.read_bytes())
        state = record.get('state', {})
        keys = ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus')
        expected_group = '/system.slice/fdec297v2-'+earlier+'.service'
        if (record.get('schema') != 'fdec297-terminal/v1' or record.get('phase') != 'complete'
                or record.get('mode') != earlier or record.get('unit') != 'fdec297v2-'+earlier
                or record.get('artifact_sha256') != prep.sha(result) or record.get('code_sha256') != code
                or tuple(state.get(k) for k in keys) != ('loaded','active','exited','success','1','0')
                or state.get('ControlGroup') not in ('',expected_group)):
            raise RuntimeError('earlier stage proof changed')


def build_configuration(prep, target, mode):
    caches = list((target/'release/build').glob('fdemailclassifier-core-*/out/fdec-native-build/CMakeCache.txt'))
    if len(caches) != 1:
        raise RuntimeError('ambiguous native configuration')
    cache = caches[0]
    flags = cache.parent/'CMakeFiles/fdec_native.dir/flags.make'
    prep.private(cache)
    prep.private(flags)
    text = cache.read_text('utf-8')
    for name, value in (('FDEC_AVX2','ON'),('FDEC_SHARED_LORA','ON'),
                        ('FDEC_SHARED_TEST_COUNTERS','ON'),('FDEC_SMALL_CPU_UBATCH','ON' if mode == 'small' else 'OFF')):
        if text.count(name+':BOOL='+value+'\n') != 1:
            raise RuntimeError('unexpected native CMake configuration')
    if text.count('FDEC_VULKAN:UNINITIALIZED=OFF\n') != 1:
        raise RuntimeError('unexpected Vulkan configuration')
    for name in ('GGML_CUDA','GGML_METAL','GGML_VULKAN'):
        if text.count(name+':BOOL=OFF\n') != 1:
            raise RuntimeError('unexpected GPU backend')
    flags_text = flags.read_text('utf-8')
    if ('-DFDEC_SMALL_CPU_UBATCH=1' in flags_text) != (mode == 'small'):
        raise RuntimeError('native compile definition mismatch')
    return {'cache':str(cache),'cache_sha256':prep.sha(cache),'flags':str(flags),'flags_sha256':prep.sha(flags)}


def build(prep, group):
    before = baseline(prep)
    for name in ('default','baseline','small'):
        if os.path.lexists(ROOT/('target-'+name)) or os.path.lexists(ROOT/(name+'-build.log')):
            raise RuntimeError('existing build requires reconciliation')
    if os.path.lexists(ROOT/'technical-test.log'):
        raise RuntimeError('existing technical test requires reconciliation')
    technical_inputs()
    manifest = json.loads((OLD/'manifest.bin').read_bytes())
    metadata = json.loads((OLD/'metadata.json').read_bytes())
    def identity(name):
        rows = [item for item in manifest['files'] if item['path'] == name]
        if len(rows) != 1:
            raise RuntimeError('ambiguous adapter')
        return rows[0]['sha256'].encode('ascii')
    identities = [metadata['q8_sha256'].encode('ascii'),
                  identity('providers/833_step650/adapter-f16.gguf'),
                  identity('providers/1234_step960/adapter-f16.gguf')]
    builds = {}
    for mode in ('default', 'baseline', 'small'):
        target = ROOT/('target-'+mode)
        target.mkdir(mode=0o700)
        env = {'PATH':'/root/fdec-linux-build-20261204/rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin:/usr/bin:/bin',
               'CARGO_HOME':'/root/fdec-linux-build-20261204/cargo',
               'RUSTUP_HOME':'/root/fdec-linux-build-20261204/rustup',
               'CARGO_TARGET_DIR':str(target), 'FDEC_LLAMA_CPP_DIR':'/root/fdec-linux-build-20261204/llama',
               'CMAKE_BUILD_PARALLEL_LEVEL':'2', 'CARGO_BUILD_JOBS':'2', 'LC_ALL':'C.UTF-8'}
        if mode != 'default':
            env['FDEC_PRIVATE_SHARED_GUARD_FILE'] = str(OLD/'guard-list.txt')
        features = 'llama-cpp-shared-lora,llama-cpp-avx2,synthetic-fixtures'
        if mode == 'small':
            features += ',llama-cpp-small-ubatch'
        command = ['cargo','test','--offline','--locked','--release','-p','fdemailclassifier-core',
                   '--features',features,'--lib','--no-run']
        log = ROOT/(mode+'-build.log')
        run(command, env, ROOT/'source', log, 1800)
        binaries = [p for p in (target/'release/deps').glob('fdemailclassifier_core-*')
                    if p.is_file() and p.stat().st_mode & 0o111]
        if len(binaries) != 1:
            raise RuntimeError('ambiguous test executable')
        binary = binaries[0]
        for directory in (target, target/'release', target/'release/deps'):
            prep.private(directory, True)
        fd = os.open(binary, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            info = os.fstat(fd)
            entry = binary.lstat()
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1
                    or (info.st_dev,info.st_ino) != (entry.st_dev,entry.st_ino)
                    or binary.resolve(strict=True) != binary):
                raise RuntimeError('invalid build executable')
            os.fchmod(fd, 0o700)
        finally:
            os.close(fd)
        prep.private(binary)
        contents = binary.read_bytes()
        expected = [False]*3 if mode == 'default' else [True]*3
        if [identity in contents for identity in identities] != expected:
            raise RuntimeError('guard identity scan failed')
        if prep.verify() != before:
            raise RuntimeError('input changed during build')
        builds[mode] = {'binary':str(binary),'sha256':prep.sha(binary),
                        'log_sha256':prep.sha(log),'features':features,
                        'qualified_identity_count':sum(expected),
                        'configuration':build_configuration(prep,target,mode)}
    if builds['small']['features'] != builds['baseline']['features']+',llama-cpp-small-ubatch':
        raise RuntimeError('build flags differ unexpectedly')
    tech_env = {'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8'}
    tech_env.update({name:entry[0] for name,entry in TECHNICAL.items()})
    tech_log = ROOT/'technical-test.log'
    run([builds['small']['binary'],'--exact',TECH,'--ignored','--nocapture','--test-threads=1'],
        tech_env, ROOT, tech_log, 600)
    text = tech_log.read_text(errors='replace')
    if '1 passed; 0 failed' not in text:
        raise RuntimeError('technical test did not execute exactly once')
    technical_inputs()
    if prep.verify() != before:
        raise RuntimeError('input changed during technical test')
    save(ROOT/'build-attestation.json', {'schema':'fdec297-build/v1','phase':'complete',
         'test_only':True,'inputs':before,'builds':builds,'technical_log_sha256':prep.sha(tech_log),
         'memory_events':events(group)})
    print('Three checked builds and shared long-input technical test completed.')


def case(prep, group, mode):
    before = baseline(prep)
    build_path = ROOT/'build-attestation.json'
    prep.private(build_path)
    build_sha = prep.sha(build_path)
    attestation = json.loads(build_path.read_bytes())
    if (attestation.get('schema') != 'fdec297-build/v1' or attestation.get('phase') != 'complete'
            or attestation.get('inputs') != before or set(attestation.get('builds', {})) != {'default','baseline','small'}):
        raise RuntimeError('invalid build attestation')
    for name in ('default','baseline','small'):
        item = attestation['builds'][name]
        binary = Path(item['binary'])
        prep.private(binary)
        if (binary.parent != ROOT/('target-'+name)/'release/deps' or prep.sha(binary) != item['sha256']
                or prep.sha(ROOT/(name+'-build.log')) != item['log_sha256']
                or build_configuration(prep,ROOT/('target-'+name),name) != item['configuration']):
            raise RuntimeError('build changed')
    if prep.sha(ROOT/'technical-test.log') != attestation['technical_log_sha256']:
        raise RuntimeError('technical test evidence changed')
    work = ROOT/('case-'+mode)
    work.mkdir(mode=0o700)
    prep.save(work/'corpus.json', (ROOT/'corpus.json').read_bytes())
    selected = attestation['builds'][mode]
    env = {'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','FDEC294_ROOT':str(work),
           'FDEC294_MASK':'0' if mode == 'default' else '7'}
    log = ROOT/(mode+'-case.log')
    started = time.monotonic()
    run([selected['binary'],'--exact',TEST,'--ignored','--nocapture','--test-threads=1'], env, work, log, 3300)
    elapsed = time.monotonic()-started
    output = work/('default.jsonl' if mode == 'default' else 'profile-7.jsonl')
    prep.private(output)
    rows = [json.loads(line) for line in output.read_bytes().splitlines()]
    count = 1 if mode == 'default' else 25
    if (len(rows) != count+2 or rows[0].get('kind') != 'start'
            or rows[-1] != {'kind':'complete','requests':count,'snapshot_released':True}
            or [row.get('index') for row in rows[1:-1]] != list(range(count))):
        raise RuntimeError('incomplete worker records')
    if mode == 'default' and (rows[1].get('outcome') != 'error' or rows[1].get('error') != 'ClassificationFailed'
                              or rows[1].get('native_decode_calls') != 0):
        raise RuntimeError('default control did not deny')
    if prep.verify() != before or prep.sha(build_path) != build_sha or prep.sha(Path(selected['binary'])) != selected['sha256']:
        raise RuntimeError('case inputs changed')
    save(ROOT/(mode+'-case.json'), {'schema':'fdec297-case/v1','phase':'complete','mode':mode,
         'inputs':before,'build_sha256':build_sha,'binary_sha256':selected['sha256'],
         'output_sha256':prep.sha(output),'log_sha256':prep.sha(log),'elapsed_seconds':elapsed,
         'process_peak_rss_bytes':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss*1024,
         'cgroup_peak_bytes':int((group/'memory.peak').read_text()),'memory_events':events(group)})
    print('Private worker case completed:', mode)


def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0,0))
    if os.geteuid() != 0 or len(sys.argv) != 2 or sys.argv[1] not in ('build','default','baseline','small'):
        raise RuntimeError('invalid case request')
    mode = sys.argv[1]
    prep = load_prepare()
    prep.private(ROOT, True)
    group = prep.load_old().load_old().load_common().isolation('fdec297v2-'+mode)
    require_prior(prep, mode)
    if mode == 'build':
        build(prep, group)
    else:
        case(prep, group, mode)


if __name__ == '__main__':
    main()
