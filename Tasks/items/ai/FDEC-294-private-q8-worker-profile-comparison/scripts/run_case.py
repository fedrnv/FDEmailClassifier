#!/usr/bin/env python3
"""Run one bounded private worker case and retain only protected detail."""
import hashlib
import json
import os
import resource
import signal
import stat
import subprocess
import sys
import time
import types
from pathlib import Path

ROOT = Path('/root/fdec294-q8-worker-20261206')
PREPARE_SHA = '71227502bf7fcaec8501a3e9731f452bc069726125cda969e76af6543b47c0d6'
TEST = 'models::selected::tests::shared_binding_tests::quantized_native_tests::fdec294_selected_q8_worker_probe'

def load_prepare():
    path = ROOT/'prepare.py'
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, 'rb') as file:
        info = os.fstat(file.fileno()); data = file.read(65537)
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) & 0o077:
        raise RuntimeError('invalid preparation helper')
    if len(data) > 65536 or hashlib.sha256(data).hexdigest() != PREPARE_SHA:
        raise RuntimeError('preparation helper changed')
    module = types.ModuleType('fdec294_case_prepare'); module.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), module.__dict__)
    return module

def save(path, data):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as file:
        json.dump(data, file, sort_keys=True, separators=(',', ':')); file.flush(); os.fsync(file.fileno())

def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    if os.geteuid() != 0 or len(sys.argv) != 2 or sys.argv[1] not in tuple(str(i) for i in range(8)):
        raise RuntimeError('invalid case')
    mask = int(sys.argv[1]); mode = 'default' if mask == 0 else f'profile-{mask}'
    prepare = load_prepare(); prepare.private(ROOT, True)
    common = prepare.load_old().load_common(); group = common.isolation('fdec294-case-'+mode)
    before = prepare.verify()
    build_path = ROOT/'build-attestation.json'; prepare.private(build_path)
    build_sha = prepare.sha(build_path)
    build = json.loads(build_path.read_bytes())
    if (build.get('schema') != 'fdec294-build/v1' or build.get('phase') != 'complete'
            or build.get('source_revision') != '94d0506' or build.get('test_only') is not True
            or build.get('inputs') != before or set(build.get('builds', {})) != {'default', 'private'}):
        raise RuntimeError('invalid build attestation')
    for build_mode, count in (('default', 0), ('private', 3)):
        item = build['builds'][build_mode]
        candidate = Path(item['binary']); prepare.private(candidate)
        log = ROOT/(build_mode+'-build.log'); prepare.private(log)
        if (candidate.parent != ROOT/('target-'+build_mode)/'release/deps'
                or not candidate.name.startswith('fdemailclassifier_core-')
                or item.get('qualified_identity_count') != count
                or prepare.sha(candidate) != item.get('sha256')
                or prepare.sha(log) != item.get('log_sha256')):
            raise RuntimeError('invalid build output')
    selected = build['builds']['default' if mask == 0 else 'private']
    binary = Path(selected['binary'])
    for suffix in ('.jsonl','-case.json','-stdout.log','-stderr.log'):
        if os.path.lexists(ROOT/(mode+suffix)): raise RuntimeError('case already attempted')
    stdout_fd = os.open(ROOT/(mode+'-stdout.log'), os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    stderr_fd = os.open(ROOT/(mode+'-stderr.log'), os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    env = {'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','FDEC294_ROOT':str(ROOT),'FDEC294_MASK':str(mask)}
    command = [str(binary), '--exact', TEST, '--ignored', '--nocapture', '--test-threads=1']
    started = time.monotonic()
    with os.fdopen(stdout_fd,'wb') as stdout, os.fdopen(stderr_fd,'wb') as stderr:
        child = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                                 env=env, cwd=ROOT, start_new_session=True)
        try: code = child.wait(timeout=3300)
        except BaseException:
            os.killpg(child.pid, signal.SIGKILL); child.wait(); raise
        stdout.flush(); os.fsync(stdout.fileno()); stderr.flush(); os.fsync(stderr.fileno())
    elapsed = time.monotonic() - started
    output = ROOT/(mode+'.jsonl')
    if code != 0 or not output.exists(): raise RuntimeError('worker probe failed; inspect private evidence')
    prepare.private(output)
    rows = [json.loads(line) for line in output.read_bytes().splitlines()]
    expected = 1 if mask == 0 else 24
    if len(rows) != expected+2 or rows[0].get('kind') != 'start' or rows[-1] != {'kind':'complete','requests':expected,'snapshot_released':True}:
        raise RuntimeError('incomplete worker records')
    if [row.get('index') for row in rows[1:-1]] != list(range(expected)):
        raise RuntimeError('worker record order mismatch')
    if prepare.verify() != before or prepare.sha(binary) != selected['sha256'] or prepare.sha(build_path) != build_sha:
        raise RuntimeError('case inputs changed')
    for build_mode in ('default', 'private'):
        item = build['builds'][build_mode]
        if (prepare.sha(Path(item['binary'])) != item['sha256']
                or prepare.sha(ROOT/(build_mode+'-build.log')) != item['log_sha256']):
            raise RuntimeError('build output changed during case')
    events = {k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
    if any(events.get(k,-1) != 0 for k in ('oom','oom_kill','max')): raise RuntimeError('case resource failure')
    save(ROOT/(mode+'-case.json'), {'schema':'fdec294-case/v1','phase':'complete','mode':mode,
         'mask':mask,'test_only':True,'real_mail':False,'inputs':before,'binary_sha256':selected['sha256'],
         'build_attestation_sha256':build_sha,
         'output_sha256':prepare.sha(output),'stdout_sha256':prepare.sha(ROOT/(mode+'-stdout.log')),
         'stderr_sha256':prepare.sha(ROOT/(mode+'-stderr.log')),'elapsed_seconds':elapsed,
         'process_peak_rss_bytes':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss*1024,
         'cgroup_peak_bytes':int((group/'memory.peak').read_text()),'memory_events':events})
    print('Private worker case completed:', mode)

if __name__ == '__main__': main()
