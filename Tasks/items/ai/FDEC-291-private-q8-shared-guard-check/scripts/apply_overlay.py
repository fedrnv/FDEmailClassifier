#!/usr/bin/env python3
"""Apply a test-only span observer to a verified, private source copy."""
import hashlib
import json
import os
import stat
import sys
import tarfile
from pathlib import Path

ARCHIVE_SHA = 'e3aa5fa6c9a16c258d6f25329f56a93273b4ec313f70f012edbcf127a07dfdf5'
PROBE_SHA = '166ebe463495dbafa986ab334a9bfeccd2f6d2ee8fe019e24437bdf870dc63b7'
BASE = {
    'crates/core/src/inference/mod.rs': 'ff26d16d360ae59ceef5e9d840b0328e0889dd558ca63c171a54c6717c9cfb63',
    'crates/core/src/inference/native.rs': '2ca8ccc9589d6ab383ba07eb0a17c1475ddd5ed404d77f0688fb90f24c7a1185',
    'crates/core/src/models/selected/manifest/shared/quantized.rs': '76e13a90152a0d7e1c5785b50412e2d54aa26545417751c70e2ba676ab287225',
    'crates/core/src/models/selected/tests/shared_binding_tests/quantized_native_tests.rs': '994a93253d61a4178dc8f3d50103bb516c103a80b3ee64a5ae6060229c86c857',
}
EXTRA = {
    'crates/core/src/inference/native.rs': r'''
#[cfg(all(test, target_os = "linux", feature = "llama-cpp-shared-lora"))]
impl SharedModels {
    pub(super) fn fdec291_guard_span(&mut self, role: usize, input: &str, span: std::ops::Range<usize>, purpose: GuardPurpose, control: &Control) -> Result<(), InferenceError> {
        self.test_origin()?;
        self.roles.get_mut(role).and_then(Option::as_mut).ok_or(InferenceError::BackendUnavailable)?
            .validate_untrusted_span(input, span, purpose, Some(control))
    }
}
''',
    'crates/core/src/inference/mod.rs': r'''
#[cfg(all(test, target_os = "linux", target_pointer_width = "64", feature = "llama-cpp-shared-lora"))]
impl SharedNativeGroup {
    pub(crate) fn fdec291_guard_span(&mut self, role: usize, input: &str, span: std::ops::Range<usize>, purpose: GuardPurpose, control: &Control) -> Result<(), InferenceError> {
        self.0.fdec291_guard_span(role, input, span, purpose, control)
    }
}
''',
    'crates/core/src/models/selected/manifest/shared/quantized.rs': r'''
#[cfg(all(test, feature = "llama-cpp-shared-lora"))]
impl QuantizedNativeSession<'_> {
    pub(crate) fn fdec291_guard_span(&mut self, role: usize, input: &str, span: std::ops::Range<usize>, purpose: crate::inference::GuardPurpose, control: &crate::inference::Control) -> Result<(), crate::inference::InferenceError> {
        self.group.fdec291_guard_span(role, input, span, purpose, control)
    }
}
''',
    'crates/core/src/models/selected/tests/shared_binding_tests/quantized_native_tests.rs': r'''
include!(concat!(env!("CARGO_MANIFEST_DIR"), "/../../Tasks/items/ai/FDEC-291-private-q8-shared-guard-check/scripts/bridge_probe.rs"));
''',
}

def sha(data):
    return hashlib.sha256(data.replace(b'\r\n', b'\n')).hexdigest()

def secure_directory(path):
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o022 or path.resolve(strict=True) != path:
        raise RuntimeError('invalid source directory')

def secure_open(path, flags):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) & 0o022 or path.resolve(strict=True) != path:
        raise RuntimeError('invalid source file')
    fd = os.open(path, flags | os.O_NOFOLLOW | os.O_CLOEXEC)
    opened = os.fstat(fd)
    if not stat.S_ISREG(opened.st_mode) or opened.st_uid != 0 or opened.st_nlink != 1 or (opened.st_dev, opened.st_ino) != (info.st_dev, info.st_ino):
        os.close(fd)
        raise RuntimeError('source file changed')
    return fd

def verify_archive(root, source):
    archive = root / 'source.tar'
    fd = secure_open(archive, os.O_RDONLY)
    with os.fdopen(fd, 'rb') as raw:
        if hashlib.file_digest(raw, 'sha256').hexdigest() != ARCHIVE_SHA:
            raise RuntimeError('source archive identity mismatch')
        raw.seek(0)
        known = set()
        with tarfile.open(fileobj=raw, mode='r:') as tar:
            for entry in tar:
                rel = Path(entry.name)
                if rel.is_absolute() or '..' in rel.parts or not (entry.isfile() or entry.isdir()):
                    raise RuntimeError('invalid archive entry')
                known.add(rel.as_posix().rstrip('/'))
                dest = source / rel
                if entry.isdir():
                    secure_directory(dest)
                    continue
                fd = secure_open(dest, os.O_RDONLY)
                with os.fdopen(fd, 'rb') as file, tar.extractfile(entry) as expected:
                    if hashlib.file_digest(file, 'sha256').digest() != hashlib.file_digest(expected, 'sha256').digest():
                        raise RuntimeError('extracted source mismatch')
        extra_root = 'Tasks/items/ai/FDEC-291-private-q8-shared-guard-check/scripts'
        allowed = {extra_root, *(extra_root + '/' + name for name in (
            'apply_overlay.py','prepare_private.py','bridge_probe.rs','verify_private.py',
            'build_private.py','run_case.py','test_overlay.py','independent_recount.py'))}
        for path in source.rglob('*'):
            relative = path.relative_to(source).as_posix()
            if relative not in known and relative not in allowed:
                raise RuntimeError('unexpected source entry')
            if path.is_dir(): secure_directory(path)
            elif relative in allowed:
                os.close(secure_open(path, os.O_RDONLY))

def main():
    if os.geteuid() != 0 or len(sys.argv) != 2:
        raise RuntimeError('invalid overlay request')
    root = Path(sys.argv[1])
    info = root.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) != 0o700 or root.resolve(strict=True) != root:
        raise RuntimeError('invalid private workspace')
    source = root / 'source'
    secure_directory(source)
    if os.path.lexists(root / 'overlay-attestation.json'):
        raise RuntimeError('overlay already attempted')
    verify_archive(root, source)
    probe = source / 'Tasks/items/ai/FDEC-291-private-q8-shared-guard-check/scripts/bridge_probe.rs'
    fd = secure_open(probe, os.O_RDONLY)
    with os.fdopen(fd, 'rb') as file: data = file.read(65537)
    if len(data) > 65536 or sha(data) != PROBE_SHA:
        raise RuntimeError('probe identity mismatch')
    originals, descriptors = {}, {}
    try:
        for relative, expected in BASE.items():
            fd = secure_open(source / relative, os.O_RDWR)
            descriptors[relative] = fd
            with os.fdopen(os.dup(fd), 'rb') as file: content = file.read()
            if sha(content) != expected or b'fdec291_guard_span' in content:
                raise RuntimeError('baseline source mismatch')
            originals[relative] = content
        result = {}
        for relative, content in originals.items():
            updated = content + b'\n' + EXTRA[relative].encode('utf-8')
            fd = descriptors[relative]
            os.lseek(fd, 0, os.SEEK_SET)
            os.ftruncate(fd, 0)
            with os.fdopen(os.dup(fd), 'wb') as file:
                file.write(updated)
                file.flush()
                os.fsync(file.fileno())
            result[relative] = sha(updated)
    finally:
        for fd in descriptors.values(): os.close(fd)
    report = {'schema':'fdec291-test-overlay/v1','test_only':True,'baseline':BASE,
              'overlay':result,'archive_sha256':ARCHIVE_SHA,'probe_sha256':sha(data)}
    path = root / 'overlay-attestation.json'
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'w', encoding='ascii') as out:
        json.dump(report, out, sort_keys=True, separators=(',', ':'))
        out.flush()
        os.fsync(out.fileno())
    print('Private test-only overlay applied to the verified source copy.')

if __name__ == '__main__':
    main()
