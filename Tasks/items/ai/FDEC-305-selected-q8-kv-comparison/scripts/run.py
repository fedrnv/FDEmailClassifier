#!/usr/bin/env python3
"""Run one bounded private build or model case and retain its evidence."""
import hashlib
import json
import os
import re
import resource
import signal
import stat
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path('/root/fdec305-selected-q8kv-20261206-v2')
OLD = Path('/root/fdec298-context-20261206-v3')
OLD_RUNNER_SHA = '00c50533faebe1ec0c4a7be2b7cb729b47d005b5c88c3854a61a591a4fe7e316'
FEATURES = 'llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,synthetic-fixtures'
TEST = 'models::selected::tests::shared_binding_tests::quantized_native_tests::fdec305_adaptive_context_probe'
MODES = ('prepare','build','technical-baseline','technical','deny','baseline-short','q8-short','baseline-long','q8-long')
TECHNICAL = {
    'FDEC_TEST_GGUF':('/root/fdec-linux-build-20261204/random-qwen.gguf',15676512,'734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6'),
    'FDEC_TEST_LORA_833':('/root/fdec283-adapter-20261206/technical-adapters-v2/adapter-833.gguf',832,'17cf25ee018168a3db7ea4b8d0fb0db45963840a901e9f59037beb03b51234c3'),
    'FDEC_TEST_LORA_1234':('/root/fdec283-adapter-20261206/technical-adapters-v2/adapter-1234.gguf',832,'ef3ce71273e3c9e45ebcdb778a6bd6fd2dfc1f2e403fabe9481dbe3bdf088f45'),
    'FDEC_TEST_Q8_1024':('/root/fdec292-bound-roles-20261206/technical-encoder-1024.gguf',181281440,'197ec096c673f1839c3915268230f8d39abe1072d7b1321fd8ee9f43506084c7'),
    'FDEC_TEST_LORA_833_1024':('/root/fdec292-bound-roles-20261206/technical-adapter-833-1024.gguf',16704,'50254df4061463b9d208e618645c2e123ab792c28df35dc326a8dee804d4fca1'),
    'FDEC_TEST_LORA_1234_1024':('/root/fdec292-bound-roles-20261206/technical-adapter-1234-1024.gguf',16704,'34c08a3323105cc08549d00f0ddbe516723b1439932debf4da32556c1f812c57'),
}


def load_prepare():
    import types
    def checked(path, directory=False):
        info = path.lstat()
        kind = stat.S_ISDIR if directory else stat.S_ISREG
        if (not kind(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o077
                or path.resolve(strict=True) != path or (not directory and info.st_nlink != 1)):
            raise RuntimeError('invalid bootstrap object')
        if directory:
            return None
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        with os.fdopen(fd, 'rb') as file:
            opened = os.fstat(file.fileno())
            if (opened.st_dev,opened.st_ino,opened.st_nlink,opened.st_size) != (info.st_dev,info.st_ino,1,info.st_size):
                raise RuntimeError('bootstrap object changed')
            data = file.read()
            after = os.fstat(file.fileno())
            if (after.st_dev,after.st_ino,after.st_nlink,after.st_size) != (opened.st_dev,opened.st_ino,1,opened.st_size):
                raise RuntimeError('bootstrap object changed during read')
        return data
    checked(Path('/root'),True)
    checked(ROOT,True)
    manifest_data = checked(ROOT/'code-sha256.json')
    expected = os.environ.get('FDEC305_CODE_SHA','')
    if len(expected) != 64 or hashlib.sha256(manifest_data).hexdigest() != expected:
        raise RuntimeError('bootstrap manifest is not pinned')
    entries = json.loads(manifest_data)
    if set(entries) != {'prepare.py','run.py','overlay.py','probe.rs','aggregate.py'}:
        raise RuntimeError('unexpected bootstrap manifest')
    data = checked(ROOT/'prepare.py')
    if hashlib.sha256(data).hexdigest() != entries['prepare.py']:
        raise RuntimeError('prepare helper identity changed')
    module = types.ModuleType('fdec305_prepare')
    module.__file__ = str(ROOT/'prepare.py')
    exec(compile(data,module.__file__,'exec'),module.__dict__)
    module.code()
    return module


def save(path, record):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as file:
        json.dump(record, file, sort_keys=True, separators=(',', ':'))
        file.flush()
        os.fsync(file.fileno())


def run(command, environment, cwd, log, timeout):
    fd = os.open(log, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as output:
        child = subprocess.Popen(command, cwd=cwd, env=environment, stdin=subprocess.DEVNULL,
                                 stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
        deadline = time.monotonic() + timeout
        while True:
            pid, status, usage = os.wait4(child.pid, os.WNOHANG)
            if pid:
                child.returncode = os.waitstatus_to_exitcode(status)
                break
            if time.monotonic() >= deadline:
                os.killpg(child.pid, signal.SIGKILL)
                _, status, usage = os.wait4(child.pid, 0)
                child.returncode = os.waitstatus_to_exitcode(status)
                output.flush()
                os.fsync(output.fileno())
                raise RuntimeError('child timed out; reconcile retained evidence')
            time.sleep(0.1)
        output.flush()
        os.fsync(output.fileno())
    if child.returncode != 0:
        raise RuntimeError('child failed; inspect retained private log')
    return {'child_peak_rss_bytes':usage.ru_maxrss*1024,'child_user_seconds':usage.ru_utime,
            'child_system_seconds':usage.ru_stime}


def events(group):
    values = {key:int(value) for key,value in (line.split() for line in (group/'memory.events').read_text().splitlines())}
    if any(values.get(key,-1) != 0 for key in ('oom','oom_kill','max')):
        raise RuntimeError('resource failure')
    return values


def fixtures():
    for path, size, digest in TECHNICAL.values():
        path = Path(path)
        if path.resolve(strict=True) != path:
            raise RuntimeError('linked technical fixture')
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        with os.fdopen(fd,'rb') as file:
            info = os.fstat(file.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o022
                    or info.st_size != size or hashlib.file_digest(file,'sha256').hexdigest() != digest):
                raise RuntimeError('technical fixture changed')


def prior_stage(prep, stage):
    artifact = ROOT/('preparation.json' if stage == 'prepare' else 'build.json' if stage == 'build' else stage+'-case.json')
    proof = ROOT/(stage+'-terminal.json')
    prep.private(artifact)
    prep.private(proof)
    data = json.loads(proof.read_bytes())
    keys = ('LoadState','ActiveState','SubState','Result','ExecMainCode','ExecMainStatus')
    if (data.get('phase') != 'complete' or data.get('stage') != stage
            or data.get('artifact_sha256') != prep.sha(artifact)
            or data.get('code_sha256') != prep.sha(ROOT/'code-sha256.json')
            or tuple(data.get('state',{}).get(k) for k in keys) != ('loaded','active','exited','success','1','0')):
        raise RuntimeError('prior stage proof invalid')


def require_prior(prep, mode):
    for earlier in MODES[:MODES.index(mode)]:
        prior_stage(prep, earlier)


def build(prep, group):
    before = prep.verify()
    fixtures()
    old_runner = prep.module(OLD/'private_run.py', OLD_RUNNER_SHA, 'fdec305_old_runner')
    identities = []
    manifest = json.loads((Path('/root/fdec291-private-q8-guard-20261206')/'manifest.bin').read_bytes())
    metadata = json.loads((Path('/root/fdec291-private-q8-guard-20261206')/'metadata.json').read_bytes())
    identities.append(metadata['q8_sha256'].encode('ascii'))
    for path in ('providers/833_step650/adapter-f16.gguf','providers/1234_step960/adapter-f16.gguf'):
        rows = [item for item in manifest['files'] if item['path'] == path]
        if len(rows) != 1:
            raise RuntimeError('ambiguous adapter identity')
        identities.append(rows[0]['sha256'].encode('ascii'))
    builds = {}
    for name in ('default','baseline','q8'):
        target = ROOT/('target-'+name)
        target.mkdir(mode=0o700)
        env = {'PATH':'/root/fdec-linux-build-20261204/rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin:/usr/bin:/bin',
               'CARGO_HOME':'/root/fdec-linux-build-20261204/cargo', 'RUSTUP_HOME':'/root/fdec-linux-build-20261204/rustup',
               'CARGO_TARGET_DIR':str(target), 'FDEC_LLAMA_CPP_DIR':'/root/fdec-linux-build-20261204/llama',
               'CMAKE_BUILD_PARALLEL_LEVEL':'2', 'CARGO_BUILD_JOBS':'2', 'LC_ALL':'C.UTF-8'}
        if name != 'default':
            env['FDEC_PRIVATE_SHARED_GUARD_FILE'] = str(ROOT/'guard-list.txt')
        log = ROOT/(name+'-build.log')
        metrics = run(['cargo','test','--offline','--locked','--release','-p','fdemailclassifier-core',
                       '--features',FEATURES + (',llama-cpp-q8-kv-cache' if name != 'baseline' else ''),'--lib','--no-run'],env,ROOT/'source',log,1800)
        binaries = [p for p in (target/'release/deps').glob('fdemailclassifier_core-*') if p.is_file() and p.stat().st_mode & 0o111]
        if len(binaries) != 1:
            raise RuntimeError('ambiguous test binary')
        binary = binaries[0]
        binary.chmod(0o700)
        prep.private(binary)
        data = binary.read_bytes()
        expected = [name != 'default']*3
        if [identity in data for identity in identities] != expected:
            raise RuntimeError('selected tuple identity scan failed')
        if prep.verify() != before:
            raise RuntimeError('source changed during build')
        configuration = old_runner.build_configuration(prep,target,name)
        cache = Path(configuration['cache']).read_text('utf-8')
        expected_cache = 'OFF' if name == 'baseline' else 'ON'
        if cache.count('FDEC_CPU_Q8_KV_CACHE:BOOL='+expected_cache+'\n') != 1:
            raise RuntimeError('unexpected cache configuration')
        builds[name] = {'binary':str(binary),'sha256':prep.sha(binary),'log_sha256':prep.sha(log),
                        'configuration':configuration,'metrics':metrics}
    # Normal library must not contain diagnostic markers or selected tuple identifiers.
    target = ROOT/'target-normal'
    target.mkdir(mode=0o700)
    env = {'PATH':'/root/fdec-linux-build-20261204/rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin:/usr/bin:/bin',
           'CARGO_HOME':'/root/fdec-linux-build-20261204/cargo', 'RUSTUP_HOME':'/root/fdec-linux-build-20261204/rustup',
           'CARGO_TARGET_DIR':str(target), 'FDEC_LLAMA_CPP_DIR':'/root/fdec-linux-build-20261204/llama',
           'CMAKE_BUILD_PARALLEL_LEVEL':'2','CARGO_BUILD_JOBS':'2','LC_ALL':'C.UTF-8'}
    log = ROOT/'normal-build.log'
    run(['cargo','build','--offline','--locked','--release','-p','fdemailclassifier-core',
         '--features','llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,llama-cpp-q8-kv-cache','--lib'],env,ROOT/'source',log,1800)
    normal = old_runner.normal_library(prep,target)
    data = Path(normal['path']).read_bytes()
    if b'FDEC305 ' in data or any(identity in data for identity in identities):
        raise RuntimeError('diagnostic data reached ordinary library')
    if prep.verify() != before:
        raise RuntimeError('source changed during build')
    save(ROOT/'build.json', {'schema':'fdec305-build/v1','phase':'complete','inputs':before,
         'builds':builds,'normal':normal,'normal_log_sha256':prep.sha(log),'memory_events':events(group)})
    print('Private and default builds verified.')


def case(prep, group, mode):
    before = prep.verify()
    build_path = ROOT/'build.json'
    prep.private(build_path)
    build_sha = prep.sha(build_path)
    build = json.loads(build_path.read_bytes())
    if build.get('phase') != 'complete' or build.get('inputs') != before:
        raise RuntimeError('build evidence invalid')
    name = 'default' if mode == 'deny' else 'baseline' if mode in ('technical-baseline','baseline-short','baseline-long') else 'q8'
    binary = Path(build['builds'][name]['binary'])
    prep.private(binary)
    if prep.sha(binary) != build['builds'][name]['sha256']:
        raise RuntimeError('binary changed')
    if mode in ('technical','technical-baseline'):
        fixtures()
    work = ROOT/('case-'+mode)
    work.mkdir(mode=0o700)
    prep.save(work/'corpus.json',(ROOT/'corpus.json').read_bytes())
    env = {'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','FDEC305_ROOT':str(work),'FDEC305_CASE':mode,
           'TMPDIR':str(work)}
    if mode in ('technical','technical-baseline'):
        env.update({key:item[0] for key,item in TECHNICAL.items()})
    log = ROOT/(mode+'-case.log')
    started = time.monotonic()
    metrics = run([str(binary),'--exact',TEST,'--ignored','--nocapture','--test-threads=1'],env,work,log,3300)
    elapsed = time.monotonic()-started
    output = work/'results.jsonl'
    prep.private(output)
    rows = [json.loads(line) for line in output.read_bytes().splitlines()]
    expected = list(range(24)) if mode in ('baseline-short','q8-short') else [24] if mode in ('baseline-long','q8-long') else [0]
    if (len(rows) != len(expected)+2 or rows[0].get('kind') != 'start'
            or rows[0].get('mode') != mode or rows[0].get('stub') is not False
            or rows[0].get('mask') != 7 or rows[0].get('threads') != 2
            or rows[0].get('context') != 2048
            or rows[-1] != {'kind':'complete','requests':len(expected),'snapshot_released':True}
            or [item.get('index') for item in rows[1:-1]] != expected):
        raise RuntimeError('incomplete worker records')
    if mode == 'deny' and (rows[1].get('outcome') != 'error' or rows[1].get('native_decode_calls') != 0):
        raise RuntimeError('default control did not deny')
    if mode == 'deny':
        deny_log = log.read_text(encoding='utf-8',errors='replace')
        if ('FDEC305 role=0 kind=general outcome=error status=backend attempts=0' not in deny_log
                or 'FDEC305 guard role=' in deny_log or 'FDEC305 decode role=' in deny_log):
            raise RuntimeError('default control did not deny at the expected guard boundary')
    cache_observations = []
    cache_lines = [line for line in log.read_text(encoding='utf-8').splitlines() if 'FDEC305 cache ' in line]
    for line in cache_lines:
        match = re.fullmatch(r'FDEC305 cache role=(\d+) flags=(-?\d+) ubatch=(\d+)', line)
        if not match:
            raise RuntimeError('malformed cache observation')
        role, flags, ubatch = map(int, match.groups())
        expected = 24 if name == 'baseline' else 7
        if flags < 0 or flags & expected != expected or ubatch != 512:
            raise RuntimeError('unexpected effective context parameters')
        cache_observations.append({'role':role,'flags':flags,'ubatch':ubatch})
    if sorted(item['role'] for item in cache_observations) != [0,1,2]:
        raise RuntimeError('missing or duplicate cache observations')
    technical_log_sha = None
    if mode in ('technical','technical-baseline'):
        verifier = prep.module(ROOT/'aggregate.py',before['scripts']['aggregate.py'],'fdec305_preflight')
        verifier.check_technical(log.read_text(encoding='utf-8'),rows[1])
        technical_log = ROOT/(mode+'-security.log')
        security_test = 'models::selected::tests::shared_binding_tests::quantized_native_tests::bound_shared_roles_security_uses_the_unadapted_encoder'
        run([str(binary),'--exact',security_test,'--ignored','--nocapture','--test-threads=1'],env,work,technical_log,1200)
        if '1 passed; 0 failed' not in technical_log.read_text(encoding='utf-8',errors='replace'):
            raise RuntimeError('technical security preflight incomplete')
        technical_log_sha = prep.sha(technical_log)
        fixtures()
    if prep.verify() != before or prep.sha(build_path) != build_sha or prep.sha(binary) != build['builds'][name]['sha256']:
        raise RuntimeError('case inputs changed')
    save(ROOT/(mode+'-case.json'), {'schema':'fdec305-case/v1','phase':'complete','mode':mode,
         'inputs':before,'build_sha256':build_sha,'binary_sha256':prep.sha(binary),
         'output_sha256':prep.sha(output),'log_sha256':prep.sha(log),'elapsed_seconds':elapsed,
         'technical_log_sha256':technical_log_sha,'cache_observations':cache_observations,
         'metrics':metrics,'cgroup_peak_bytes':int((group/'memory.peak').read_text()),'memory_events':events(group)})
    print('Private worker case completed:',mode)


def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    if os.geteuid() != 0 or len(sys.argv) != 2 or sys.argv[1] not in MODES[1:]:
        raise RuntimeError('invalid case request')
    mode = sys.argv[1]
    prep = load_prepare()
    prep.private(ROOT,True)
    group = prep.old().previous().load_old().load_old().load_common().isolation('fdec305-v2-'+mode)
    require_prior(prep, mode)
    if mode == 'build':
        build(prep,group)
    else:
        case(prep,group,mode)


if __name__ == '__main__':
    main()
