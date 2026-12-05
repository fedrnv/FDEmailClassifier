"""Exercise the ordinary Python/native startup timeout with synthetic data.

The Linux interposer is compiled only in a disposable subprocess fixture. It
blocks a proven llama loader frame, not candidate preparation or a Python mock.
"""

import gc
import hashlib
import os
from pathlib import Path
import select
import struct
import subprocess
import sys
import tempfile
import time
import unittest

import fdemailclassifier as fdec

_FIXTURE = {
    'manifest.bin': 'eb371f91153131375e3c2c54c4ba59b09edbda3dbfaf15fde18dec373ea7b244',
    'description.bin': '9f08126d7687520a2cca61a325538f98d17afcbf2a6fe97d0dd7c360113806dd',
    'issuer.bin': 'fe812c12f3ab4ce6ac5db69ac352f906cb1b11ef43fb33e252ef7ff552263889',
    'grant-a.bin': '584a39f225c8360b8ac3e36d7e850479d889063247448d4d9af3178837bc62bf',
    'grant-a.sig': '726bb4210e84a409eefb912a51186b1426bffef1435a640cfc0019f9028b1960',
    'status-5.bin': '0c997de67e4877491a5a1d3c11096b99a7fa5d4f0ab393d9c50362d8a05e9411',
    'status-5.sig': '247286468dbb727e0df643bcbe98882ebf39aed0f6eb8ce1cf6c9dfe6d822da0',
    '734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6.gguf':
        '734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6',
}


def _inputs(root):
    digest = lambda value: hashlib.sha256(value).hexdigest()
    values = {name: (root / name).read_bytes() for name in _FIXTURE}
    for name, expected in _FIXTURE.items():
        if digest(values[name]) != expected:
            raise AssertionError('public synthetic fixture identity mismatch: ' + name)
    read = values.__getitem__
    manifest, description = read('manifest.bin'), read('description.bin')
    signed = {'issuer_public_key': read('issuer.bin'), 'grant': read('grant-a.bin'),
              'grant_signature': read('grant-a.sig'), 'status': read('status-5.bin'),
              'status_signature': read('status-5.sig'), 'manifest_sha256': digest(manifest),
              'description_sha256': digest(description), 'installation_sha256': 'd' * 64,
              'status_sha256': digest(read('status-5.bin')), 'minimum_status_revision': 5,
              'now_utc_seconds': 150, 'maximum_status_age_seconds': 60,
              'maximum_grant_lifetime_seconds': 100}
    return manifest, description, signed


def _child():
    root = Path(os.environ['FDEC_TEST_HOST_NATIVE_FIXTURE'])
    manifest, description, signed = _inputs(root)
    progress = int(os.environ['FDEC_TEST_BARRIER_PROGRESS_FD'])
    def signal(value):
        if os.write(progress, value + struct.pack('!Q', time.monotonic_ns())) != 9:
            raise AssertionError('short test signal')
    def prepare():
        return fdec.prepare_candidate(str(root), 15_677_536, 15_676_512 * 8,
                                      manifest, hashlib.sha256(manifest).hexdigest(),
                                      description, 'und', signed)
    candidate = prepare()
    bundle = candidate.prepare_native(signed)
    del candidate
    gc.collect()
    signal(b'S')
    try:
        bundle.start_host_controlled(signed, startup_timeout_seconds=3)
    except TimeoutError:
        signal(b'T')
    else:
        raise AssertionError('startup did not time out')
    for method in (bundle.recheck, bundle.start_host_controlled):
        try:
            method(signed)
        except fdec.ModelUnavailableError:
            pass
        else:
            raise AssertionError('timed-out bundle remained usable')
    del method, bundle
    gc.collect()
    try:
        unexpected = prepare()
    except fdec.BusyError:
        pass
    else:
        del unexpected
        raise AssertionError('candidate permit released while loader was blocked')
    signal(b'B')
    deadline = time.monotonic() + 30
    while True:
        try:
            replacement = prepare()
            break
        except fdec.BusyError:
            if time.monotonic() >= deadline:
                raise AssertionError('candidate permit was not released after worker exit') from None
            time.sleep(.02)
    replacement_bundle = replacement.prepare_native(signed)
    signal(b'P')
    runtime = replacement_bundle.start_host_controlled(signed, startup_timeout_seconds=60)
    if type(runtime) is not fdec._native.NativeClassifier:
        raise AssertionError('replacement did not create an ordinary native classifier')
    signal(b'C')
    runtime.close(); runtime.close()
    del runtime, replacement_bundle, replacement
    gc.collect()
    deadline = time.monotonic() + 30
    while True:
        try:
            final = prepare()
            break
        except fdec.BusyError:
            if time.monotonic() >= deadline:
                raise AssertionError('candidate permit remained held after close') from None
            time.sleep(.02)
    del final
    gc.collect()
    signal(b'R')


@unittest.skipUnless(sys.platform == 'linux' and os.environ.get('FDEC_TEST_HOST_NATIVE_FIXTURE'),
                     'requires Linux, ordinary CPU extension and the public technical GGUF fixture')
class HostStartupTimeoutTests(unittest.TestCase):
    def test_native_loader_timeout_retains_python_quota_until_worker_exits(self):
        self.assertFalse([name for name in dir(fdec._native) if name.startswith('_synthetic_')])
        self.assertFalse([name for name in dir(fdec.PreliminaryNativeBundle) if name.startswith('_synthetic_')])
        self.assertFalse(os.environ.get('LD_PRELOAD'), 'run this isolated check without another interposer')
        module = os.path.abspath(fdec._native.__file__)
        symbols = subprocess.run(['nm', '-S', '--defined-only', module], check=True,
                                 capture_output=True, text=True).stdout
        ranges = set()
        for line in symbols.splitlines():
            fields = line.split(maxsplit=3)
            if len(fields) != 4:
                continue
            start, size, _, name = fields
            if (name == 'gguf_init_from_file' or name.startswith('_ZN18llama_model_loaderC')
                    or name.startswith('_ZL31llama_model_load_from_file_impl')):
                first, length = int(start, 16), int(size, 16)
                if length:
                    ranges.add((first, first + length))
        self.assertTrue(ranges, 'ordinary CPU extension has no inspectable native loader symbols')
        source = Path(__file__).parent / 'fixtures' / 'startup_barrier.c'
        with tempfile.TemporaryDirectory(prefix='fdec032-startup-timeout-') as tmp:
            library = Path(tmp) / 'startup_barrier.so'
            subprocess.run(['cc', '-shared', '-fPIC', '-O2', '-Wall', '-Wextra', '-Werror',
                            str(source), '-o', str(library), '-ldl', '-pthread'], check=True,
                           capture_output=True)
            release_r, release_w = os.pipe()
            progress_r, progress_w = os.pipe()
            descriptors = [release_r, release_w, progress_r, progress_w]
            process = None
            with tempfile.TemporaryFile() as log:
                try:
                    env = os.environ.copy()
                    env.update(LD_PRELOAD=str(library), FDEC_TEST_BARRIER_CHILD='1',
                               FDEC_TEST_BARRIER_MODULE=module,
                               FDEC_TEST_BARRIER_RANGES=','.join(f'{a:x}-{b:x}' for a, b in sorted(ranges)),
                               FDEC_TEST_BARRIER_READY_FD=str(progress_w),
                               FDEC_TEST_BARRIER_RELEASE_FD=str(release_r),
                               FDEC_TEST_BARRIER_PROGRESS_FD=str(progress_w))
                    process = subprocess.Popen([sys.executable, '-B', str(Path(__file__).resolve())],
                                               env=env, pass_fds=(release_r, progress_w),
                                               stdout=log, stderr=log)
                    for fd in (release_r, progress_w):
                        os.close(fd); descriptors.remove(fd)
                    def marker(expected, timeout):
                        deadline = time.monotonic() + timeout
                        packet = b''
                        while time.monotonic() < deadline:
                            if select.select([progress_r], [], [], .1)[0]:
                                chunk = os.read(progress_r, 9 - len(packet))
                                if not chunk:
                                    break
                                packet += chunk
                                if len(packet) == 9:
                                    self.assertEqual(packet[:1], expected)
                                    return struct.unpack('!Q', packet[1:])[0]
                            if process.poll() is not None:
                                break
                        log.flush(); log.seek(0, os.SEEK_END); size = log.tell()
                        log.seek(max(0, size - 4000))
                        self.fail('child did not produce expected marker; synthetic log tail: '
                                  + log.read().decode('utf8', errors='replace'))
                    started = marker(b'S', 30)
                    native = marker(b'N', 10)  # proven llama stack before the earliest timeout
                    timed_out = marker(b'T', 10)
                    self.assertGreater(native, started)
                    self.assertLess(native - started, 3_000_000_000)
                    self.assertGreaterEqual(timed_out - started, 3_000_000_000)
                    self.assertGreater(timed_out, native)
                    marker(b'B', 10)  # BusyError after Python GC, still inside the barrier
                    self.assertIsNone(process.poll(), 'worker process exited before release')
                    os.write(release_w, b'X')
                    marker(b'P', 40)  # teardown and replacement candidate/bundle
                    marker(b'C', 70)  # replacement native startup
                    marker(b'R', 40)  # replacement close and quota release
                    self.assertEqual(process.wait(timeout=10), 0)
                finally:
                    if process is not None and process.poll() is None:
                        process.kill(); process.wait(timeout=10)
                    for fd in descriptors:
                        os.close(fd)


if __name__ == '__main__':
    if os.environ.get('FDEC_TEST_BARRIER_CHILD') == '1':
        _child()
    else:
        unittest.main()
