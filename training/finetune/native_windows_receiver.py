"""Owner-bound native Windows CPU receiver for the original workstation."""

import hashlib
import importlib.metadata
import os
from pathlib import Path
import platform
import subprocess
import sys
import unicodedata
import uuid

from cpu_return_receiver import AuthorizedReceiver
from ingest_dataset import reject_links
from trainer_config import TrainerError
import windows_job


def host_identity():
    if sys.platform != 'win32' or os.name != 'nt' or platform.machine().lower() not in ('amd64', 'x86_64'):
        raise TrainerError('receiver_requires_owner_selected_windows')
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Cryptography', 0,
                            winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
            value, kind = winreg.QueryValueEx(key, 'MachineGuid')
        if kind != winreg.REG_SZ or not isinstance(value, str):
            raise ValueError()
        raw = str(uuid.UUID(value)).encode('ascii')
    except Exception:
        raise TrainerError('receiver_host_identity_unavailable') from None
    return hashlib.sha256(b'fdec-windows-host/v1\0' + raw).hexdigest()


def cmake_executable():
    """Use the locally installed Visual Studio CMake, not an arbitrary PATH entry."""
    from common import ExportError
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Windows\CurrentVersion', 0,
                            winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
            value, kind = winreg.QueryValueEx(key, 'ProgramFilesDir (x86)')
        if kind != winreg.REG_SZ or not isinstance(value, str):
            raise ValueError()
        program_files = reject_links(value).resolve()
        installer = reject_links(program_files / 'Microsoft Visual Studio/Installer/vswhere.exe')
        result = subprocess.run([str(installer), '-latest', '-products', '*', '-requires',
                                 'Microsoft.VisualStudio.Component.VC.Tools.x86.x64',
                                 '-property', 'installationPath'], capture_output=True, timeout=30)
        if result.returncode:
            raise ValueError()
        installation = reject_links(result.stdout.decode('utf-8-sig').strip()).resolve()
        if not installation.is_relative_to(program_files / 'Microsoft Visual Studio'):
            raise ValueError()
        cmake = reject_links(installation / 'Common7/IDE/CommonExtensions/Microsoft/CMake/CMake/bin/cmake.exe')
        if not cmake.is_file():
            raise ValueError()
        return cmake
    except Exception:
        raise ExportError('native_windows_build_toolchain_unavailable') from None


class NativeWindowsReceiver(AuthorizedReceiver):
    def expected_target(self):
        return 'windows-native-x86_64-cpu'

    def provenance_label(self):
        return 'fdec-original-workstation-native-windows-cpu/v1'

    def selected_host_identity(self):
        return host_identity()

    def run_process(self, command, *, timeout, environment):
        return windows_job.run(command, timeout=timeout, environment=environment)

    def require_runtime(self):
        if sys.platform != 'win32' or sys.version_info[:2] != (3, 14) or unicodedata.unidata_version != '16.0.0':
            raise TrainerError('receiver_cpu_runtime_unverified')
        required = {'torch': '2.15.0', 'transformers': '5.23.0', 'peft': '0.22.0',
                    'numpy': '2.5.5', 'safetensors': '0.8.0'}
        try:
            if any(importlib.metadata.version(name) != version for name, version in required.items()):
                raise ValueError()
        except Exception:
            raise TrainerError('receiver_cpu_runtime_unverified') from None

    def build(self, checkout, directory, source_revision):
        from common import ExportError, digest_file
        directory = reject_links(directory)
        if directory.exists():
            raise ExportError('runtime_build_directory_exists')
        cmake = str(cmake_executable())
        commands = [
            [cmake, '-G', 'Visual Studio 17 2022', '-A', 'x64', '-S', str(checkout), '-B', str(directory),
             '-DBUILD_SHARED_LIBS=OFF', '-DLLAMA_CURL=OFF', '-DLLAMA_OPENSSL=OFF', '-DGGML_NATIVE=OFF',
             '-DGGML_CUDA=OFF', '-DGGML_METAL=OFF', '-DLLAMA_BUILD_TESTS=OFF',
             '-DLLAMA_BUILD_TOOLS=ON', '-DLLAMA_BUILD_EXAMPLES=ON'],
            [cmake, '--build', str(directory), '--config', 'Release', '--target', 'llama-completion', '--parallel', '4'],
        ]
        environment = os.environ.copy()
        environment.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_DATASETS_OFFLINE='1')
        for command in commands:
            try:
                result = self.run_process(command, timeout=3600, environment=environment)
            except (OSError, subprocess.TimeoutExpired):
                raise ExportError('pinned_runtime_build_failed') from None
            if result.returncode:
                raise ExportError('pinned_runtime_build_failed')
        executable = reject_links(directory / 'bin/Release/llama-completion.exe')
        if not executable.is_file():
            raise ExportError('built_runtime_missing')
        return executable, {'source_revision': source_revision,
                            'executable_sha256': digest_file(executable, 1_000_000_000)['sha256'],
                            'cmake_cache_sha256': digest_file(directory / 'CMakeCache.txt', 10_000_000)['sha256'],
                            'build': 'fresh-cmake-native-windows-cpu-static-completion; not a redistributed runtime'}
