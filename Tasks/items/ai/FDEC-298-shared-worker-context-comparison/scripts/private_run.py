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

ROOT = Path('/root/fdec298-context-20261206-v3')
OLD = Path('/root/fdec291-private-q8-guard-20261206')
TEST = 'models::selected::tests::shared_binding_tests::quantized_native_tests::fdec298_selected_q8_context_probe'
TECH = 'inference::tests::fdec298_context_boundaries'
ROUTE_TEST = 'runtime::selected::shared::tests::fdec298_route_fallback_and_guard_failure'
PREPARE_SHA = '474ef3648ac8a45e3923e295955bd804a109d6dd83e40419109745e12bdc0c82'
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
    module = types.ModuleType('fdec298_prepare')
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
    if record.get('schema') != 'fdec298-preparation/v1' or record.get('phase') != 'complete':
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
    if set(entries) != {'controller.py','private_prepare.py','private_run.py','overlay.py','boundary_probe.rs','route_probe.rs'}:
        raise RuntimeError('unexpected code manifest')
    for name in ('controller.py','private_prepare.py','private_run.py','overlay.py','boundary_probe.rs','route_probe.rs'):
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
        expected_group = '/system.slice/fdec298v3-'+earlier+'.service'
        if (record.get('schema') != 'fdec298-terminal/v1' or record.get('phase') != 'complete'
                or record.get('mode') != earlier or record.get('unit') != 'fdec298v3-'+earlier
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
                        ('FDEC_SHARED_TEST_COUNTERS','ON'),('FDEC_SMALL_CPU_UBATCH','ON')):
        if text.count(name+':BOOL='+value+'\n') != 1:
            raise RuntimeError('unexpected native CMake configuration')
    if text.count('FDEC_VULKAN:UNINITIALIZED=OFF\n') != 1:
        raise RuntimeError('unexpected Vulkan configuration')
    for name in ('GGML_CUDA','GGML_METAL','GGML_VULKAN'):
        if text.count(name+':BOOL=OFF\n') != 1:
            raise RuntimeError('unexpected GPU backend')
    flags_text = flags.read_text('utf-8')
    if '-DFDEC_SMALL_CPU_UBATCH=1' not in flags_text:
        raise RuntimeError('native compile definition mismatch')
    return {'cache':str(cache),'cache_sha256':prep.sha(cache),'flags':str(flags),'flags_sha256':prep.sha(flags)}


def normal_library(prep, target):
    for directory in (target,target/'release',target/'release/deps'):
        prep.private(directory,True)
    libraries = list((target/'release/deps').glob('libfdemailclassifier_core-*.rlib'))
    if len(libraries) != 1:
        raise RuntimeError('ambiguous normal library')
    path, alias = libraries[0], target/'release/libfdemailclassifier_core.rlib'
    entry, other = path.lstat(), alias.lstat()
    if (not stat.S_ISREG(entry.st_mode) or not stat.S_ISREG(other.st_mode)
            or entry.st_uid != 0 or other.st_uid != 0 or stat.S_IMODE(entry.st_mode) & 0o077
            or entry.st_nlink != 2 or other.st_nlink != 2
            or (entry.st_dev,entry.st_ino) != (other.st_dev,other.st_ino)
            or path.resolve(strict=True) != path or alias.resolve(strict=True) != alias):
        raise RuntimeError('unexpected normal library links')
    fd = os.open(path,os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as file:
        opened = os.fstat(file.fileno())
        if (opened.st_dev,opened.st_ino,opened.st_nlink) != (entry.st_dev,entry.st_ino,2):
            raise RuntimeError('normal library changed before reading')
        data = file.read()
        after = os.fstat(file.fileno())
        if (after.st_dev,after.st_ino,after.st_nlink,after.st_size) != (entry.st_dev,entry.st_ino,2,entry.st_size):
            raise RuntimeError('normal library changed during reading')
    if any(marker in data for marker in (b'FDEC298 general role=',b'FDEC298 security status=',b'FDEC298 guard role=')):
        raise RuntimeError('test diagnostics included in ordinary library')
    return {'path':str(path),'sha256':hashlib.sha256(data).hexdigest()}


def build(prep, group):
    before = baseline(prep)
    for name in ('default','private','normal'):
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
    for mode in ('default', 'private'):
        target = ROOT/('target-'+mode)
        target.mkdir(mode=0o700)
        env = {'PATH':'/root/fdec-linux-build-20261204/rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin:/usr/bin:/bin',
               'CARGO_HOME':'/root/fdec-linux-build-20261204/cargo',
               'RUSTUP_HOME':'/root/fdec-linux-build-20261204/rustup',
               'CARGO_TARGET_DIR':str(target), 'FDEC_LLAMA_CPP_DIR':'/root/fdec-linux-build-20261204/llama',
               'CMAKE_BUILD_PARALLEL_LEVEL':'2', 'CARGO_BUILD_JOBS':'2', 'LC_ALL':'C.UTF-8'}
        if mode != 'default':
            env['FDEC_PRIVATE_SHARED_GUARD_FILE'] = str(OLD/'guard-list.txt')
        features = 'llama-cpp-shared-lora,llama-cpp-avx2,synthetic-fixtures,llama-cpp-small-ubatch'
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
    if builds['private']['features'] != builds['default']['features']:
        raise RuntimeError('build flags differ unexpectedly')
    target = ROOT/'target-normal'
    target.mkdir(mode=0o700)
    env = {'PATH':'/root/fdec-linux-build-20261204/rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin:/usr/bin:/bin',
           'CARGO_HOME':'/root/fdec-linux-build-20261204/cargo',
           'RUSTUP_HOME':'/root/fdec-linux-build-20261204/rustup',
           'CARGO_TARGET_DIR':str(target), 'FDEC_LLAMA_CPP_DIR':'/root/fdec-linux-build-20261204/llama',
           'CMAKE_BUILD_PARALLEL_LEVEL':'2', 'CARGO_BUILD_JOBS':'2', 'LC_ALL':'C.UTF-8'}
    normal_log = ROOT/'normal-build.log'
    run(['cargo','build','--offline','--locked','--release','-p','fdemailclassifier-core',
         '--features','llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch','--lib'],
        env,ROOT/'source',normal_log,1800)
    normal = normal_library(prep,target)
    tech_env = {'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8'}
    tech_env.update({name:entry[0] for name,entry in TECHNICAL.items()})
    tech_log = ROOT/'technical-test.log'
    run([builds['private']['binary'],'--exact',TECH,'--ignored','--nocapture','--test-threads=1'],
        tech_env, ROOT, tech_log, 600)
    text = tech_log.read_text(errors='replace')
    if '1 passed; 0 failed' not in text:
        raise RuntimeError('technical test did not execute exactly once')
    route_log = ROOT/'route-test.log'
    run([builds['private']['binary'],'--exact',ROUTE_TEST,'--nocapture','--test-threads=1'],
        tech_env,ROOT,route_log,300)
    if '1 passed; 0 failed' not in route_log.read_text(errors='replace'):
        raise RuntimeError('synthetic route test did not execute exactly once')
    technical_inputs()
    if prep.verify() != before:
        raise RuntimeError('input changed during technical test')
    save(ROOT/'build-attestation.json', {'schema':'fdec298-build/v1','phase':'complete',
         'test_only':True,'inputs':before,'builds':builds,'technical_log_sha256':prep.sha(tech_log),
         'route_log_sha256':prep.sha(route_log),'normal_log_sha256':prep.sha(normal_log),
         'normal_library':normal['path'],'normal_library_sha256':normal['sha256'],
         'memory_events':events(group)})
    print('Two checked builds and native context boundary test completed.')


def case(prep, group, mode):
    before = baseline(prep)
    build_path = ROOT/'build-attestation.json'
    prep.private(build_path)
    build_sha = prep.sha(build_path)
    attestation = json.loads(build_path.read_bytes())
    if (attestation.get('schema') != 'fdec298-build/v1' or attestation.get('phase') != 'complete'
            or attestation.get('inputs') != before or set(attestation.get('builds', {})) != {'default','private'}):
        raise RuntimeError('invalid build attestation')
    for name in ('default','private'):
        item = attestation['builds'][name]
        binary = Path(item['binary'])
        prep.private(binary)
        if (binary.parent != ROOT/('target-'+name)/'release/deps' or prep.sha(binary) != item['sha256']
                or prep.sha(ROOT/(name+'-build.log')) != item['log_sha256']
                or build_configuration(prep,ROOT/('target-'+name),name) != item['configuration']):
            raise RuntimeError('build changed')
    if prep.sha(ROOT/'technical-test.log') != attestation['technical_log_sha256']:
        raise RuntimeError('technical test evidence changed')
    for name,key in (('route-test.log','route_log_sha256'),('normal-build.log','normal_log_sha256')):
        if prep.sha(ROOT/name) != attestation[key]:
            raise RuntimeError('additional build evidence changed')
    normal = normal_library(prep,ROOT/'target-normal')
    if normal != {'path':attestation['normal_library'],'sha256':attestation['normal_library_sha256']}:
        raise RuntimeError('ordinary library changed')
    work = ROOT/('case-'+mode)
    work.mkdir(mode=0o700)
    prep.save(work/'corpus.json', (ROOT/'corpus.json').read_bytes())
    selected = attestation['builds']['default' if mode == 'default' else 'private']
    env = {'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','FDEC294_ROOT':str(work),
           'FDEC294_MASK':'0' if mode == 'default' else '7',
           'FDEC298_CONTEXT':'1280' if mode == 'small' else '2048'}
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
            or [row.get('index') for row in rows[1:-1]] != list(range(count))
            or rows[0].get('context') != (1280 if mode == 'small' else 2048)
            or rows[0].get('threads') != 2 or rows[0].get('stub') is not False):
        raise RuntimeError('incomplete worker records')
    if mode == 'default' and (rows[1].get('outcome') != 'error' or rows[1].get('error') != 'ClassificationFailed'
                              or rows[1].get('native_decode_calls') != 0):
        raise RuntimeError('default control did not deny')
    if prep.verify() != before or prep.sha(build_path) != build_sha or prep.sha(Path(selected['binary'])) != selected['sha256']:
        raise RuntimeError('case inputs changed')
    save(ROOT/(mode+'-case.json'), {'schema':'fdec298-case/v1','phase':'complete','mode':mode,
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
    group = prep.previous().load_old().load_old().load_common().isolation('fdec298v3-'+mode)
    require_prior(prep, mode)
    if mode == 'build':
        build(prep, group)
    else:
        case(prep, group, mode)


if __name__ == '__main__':
    main()
