"""Owner-bound WSL receiver for a frozen, authenticated MLX return.

This module supplies only the explicit CPU compatibility path.  It never
creates owner approval, grants data rights, or changes the producer checkout.
"""

from datetime import datetime, timezone
from contextlib import contextmanager
import hashlib
import hmac
import importlib.metadata
import os
from pathlib import Path
import platform
import re
import signal
import secrets
import subprocess
import sys
import tempfile
import unicodedata

from trainer_config import TrainerError
from ingest_dataset import reject_links
import mlx_handoff as handoff
import portable_source
import private_paths


def _run(command, *, timeout, environment):
    """Stop the complete owned process group on timeout or interruption."""
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               env=environment, start_new_session=True)
    try:
        stdout, stderr = process.communicate(timeout=timeout)
    except BaseException:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            process.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.communicate()
        raise
    return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)


def host_identity():
    """Return a private binding for the selected Windows WSL2 workstation."""
    if (sys.platform != 'linux' or platform.machine() != 'x86_64'
            or 'microsoft' not in platform.release().lower()
            or 'wsl2' not in platform.release().lower()):
        raise TrainerError('receiver_requires_owner_selected_wsl2')
    try:
        raw = reject_links('/etc/machine-id').read_text(encoding='ascii').strip()
    except Exception:
        raise TrainerError('receiver_host_identity_unavailable') from None
    if not re.fullmatch('[a-f0-9]{32}', raw):
        raise TrainerError('receiver_host_identity_unavailable')
    return hashlib.sha256(b'fdec-wsl-host/v1\0' + raw.encode('ascii')).hexdigest()


def _envelope(directory, authorization, *, verify_source=True):
    """Authenticate the actual return using the frozen producer primitives."""
    authorization.authorize('actual-training', source=verify_source)
    directory = reject_links(directory)
    private_paths.verify(directory)
    manifest = handoff.read(directory / 'manifest.json')
    receipt = handoff.read(directory / 'receipt.json')
    if (not isinstance(receipt, dict) or set(receipt) != {'schema', 'manifest_sha256', 'hmac_sha256'}
            or receipt['schema'] != 'fdec-mlx-return-receipt/v1'
            or receipt['manifest_sha256'] != handoff.digest(manifest)
            or not isinstance(receipt['hmac_sha256'], str)
            or not hmac.compare_digest(receipt['hmac_sha256'], handoff.signature(manifest, authorization.key, b'fdec-mlx-return/v1\0'))):
        raise TrainerError('return_receipt_rejected')
    if (manifest.get('schema') != 'fdec-mlx-return/v1'
            or manifest.get('source') != authorization.manifest['source']
            or manifest.get('handoff_sha256') != authorization.sha256
            or manifest.get('owner_confirmation_sha256') != authorization.approval_sha256
            or manifest.get('purpose') != 'actual-training'
            or manifest.get('public_weight_permission') is not False):
        raise TrainerError('return_context_changed')
    names = set()
    for row in manifest['files']:
        name = row['path']
        if (set(row) != {'path', 'sha256', 'size'} or name not in handoff.RETURN_FILES or name in names
                or handoff.file_identity(directory / name) != {key: row[key] for key in ('sha256', 'size')}):
            raise TrainerError('return_artifact_changed')
        names.add(name)
    actual = {p.relative_to(directory).as_posix() for p in directory.rglob('*') if p.is_file()}
    for path in directory.rglob('*'):
        reject_links(path)
    if actual != names | {'.owner', 'manifest.json', 'receipt.json'}:
        raise TrainerError('return_inventory_changed')
    required = {'checkpoint/.owner', 'checkpoint/state.safetensors', 'checkpoint/metadata.json',
                'checkpoint/receipt.json', 'adapter/adapter_model.safetensors', 'adapter/adapter_config.json',
                'evaluation/report.json', 'evaluation/probe.safetensors', 'evaluation/receipt.json'}
    report = manifest.get('report', {})
    if (not required <= names or not isinstance(report, dict)
            or report.get('schema') != 'fdec-mlx-trained-return/v1'
            or report.get('simulation') is not False or report.get('actual_apple_execution') is not True
            or report.get('actual_email_training') is not True or report.get('checkpoint_complete') is not True):
        raise TrainerError('actual_training_return_incomplete')
    return manifest


class AuthorizedReceiver:
    """Revalidate the external owner decision and immutable return context."""

    def expected_target(self):
        return 'windows-wsl2-x86_64-cpu'

    def provenance_label(self):
        return 'fdec-original-workstation-wsl2-cpu/v1'

    def selected_host_identity(self):
        return host_identity()

    def run_process(self, command, *, timeout, environment):
        return _run(command, timeout=timeout, environment=environment)

    def __init__(self, authorization, directory, owner_file):
        self.authorization = authorization
        self.directory = reject_links(directory).resolve()
        self.owner_file = reject_links(owner_file).resolve()
        self.manifest = _envelope(self.directory, authorization)
        if authorization.manifest.get('origin') != {'platform': 'darwin', 'architecture': 'arm64'}:
            raise TrainerError('receiver_origin_not_supported')
        self.owner_sha256 = None
        self.check(authorization, self.directory)

    def check(self, authorization, directory, *, full=False):
        if authorization is not self.authorization or reject_links(directory).resolve() != self.directory:
            raise TrainerError('receiver_context_changed')
        authorization.authorize('actual-training', source=full)
        if portable_source.command(self.owner_file.parent, ['rev-parse', '--show-toplevel'], check=False).returncode == 0:
            raise TrainerError('receiver_owner_confirmation_must_be_outside_git')
        private_paths.verify(self.owner_file.parent)
        try:
            approval = handoff.read(self.owner_file, 16000)
        except Exception:
            raise TrainerError('receiver_owner_confirmation_unavailable') from None
        required = {'schema', 'source_sha', 'handoff_sha256', 'return_sha256', 'host_sha256',
                    'target', 'confirmation', 'recorded_at'}
        if (not isinstance(approval, dict) or set(approval) != required
                or approval['schema'] != 'fdec-owner-return/v1'
                or approval['source_sha'] != authorization.manifest['source']['source_sha']
                or approval['handoff_sha256'] != authorization.sha256
                or approval['return_sha256'] != handoff.digest(self.manifest)
                or approval['host_sha256'] != self.selected_host_identity()
                or approval['target'] != self.expected_target()
                or approval['confirmation'] != 'explicit-project-owner-original-workstation-return'):
            raise TrainerError('receiver_owner_confirmation_not_bound')
        try:
            recorded = datetime.fromisoformat(approval['recorded_at'].replace('Z', '+00:00'))
            if recorded.tzinfo is None or recorded > datetime.now(timezone.utc):
                raise ValueError()
        except Exception:
            raise TrainerError('receiver_owner_confirmation_time_invalid') from None
        current = handoff.digest(approval)
        if self.owner_sha256 is not None and current != self.owner_sha256:
            raise TrainerError('receiver_owner_confirmation_changed')
        self.owner_sha256 = current
        # Recheck the return bytes as well as the owner decision.  The adapter
        # is opened again by PEFT after its checkpoint comparison.
        if _envelope(self.directory, authorization, verify_source=False) != self.manifest:
            raise TrainerError('return_context_changed')

    def require_runtime(self):
        if sys.version_info[:2] != (3, 14) or unicodedata.unidata_version != '16.0.0':
            raise TrainerError('receiver_cpu_runtime_unverified')
        required = {'torch': '2.15.0+cpu', 'transformers': '5.23.0', 'peft': '0.22.0',
                    'numpy': '2.5.5', 'safetensors': '0.8.0'}
        try:
            if any(importlib.metadata.version(name) != version for name, version in required.items()):
                raise ValueError()
        except Exception:
            raise TrainerError('receiver_cpu_runtime_unverified') from None

    @contextmanager
    def frozen_adapter(self, authorization, directory):
        """Use authenticated adapter bytes for both comparison and PEFT load."""
        self.check(authorization, directory)
        rows = {row['path']: row for row in self.manifest['files']}
        parent = self.directory.parent.resolve()
        with tempfile.TemporaryDirectory(prefix='fdec-receiver-adapter-', dir=parent) as name:
            stage = Path(name).resolve()
            if not stage.is_relative_to(parent) or not stage.name.startswith('fdec-receiver-adapter-'):
                raise TrainerError('unsafe_receiver_adapter_staging')
            token = secrets.token_hex(32)
            (stage / '.owner').write_text(token, encoding='ascii')
            private_paths.verify(stage, owner_token=token)
            target = stage / 'adapter'
            # On Windows, 0700 creates a separate OWNER RIGHTS ACE; inherit
            # the already protected stage ACL instead and verify it below.
            if os.name == 'nt':
                target.mkdir()
            else:
                target.mkdir(mode=0o700)
            for name in ('adapter_config.json', 'adapter_model.safetensors'):
                relative = 'adapter/' + name
                row = rows[relative]
                size, digest = 0, hashlib.sha256()
                with reject_links(self.directory / relative).open('rb') as source, (target / name).open('xb') as output:
                    os.chmod(target / name, 0o600)
                    while chunk := source.read(1024 * 1024):
                        size += len(chunk)
                        if size > row['size']:
                            raise TrainerError('return_artifact_changed')
                        digest.update(chunk)
                        output.write(chunk)
                if size != row['size'] or digest.hexdigest() != row['sha256']:
                    raise TrainerError('return_artifact_changed')
            private_paths.verify(stage)
            self.check(authorization, directory)
            yield target
            self.check(authorization, directory, full=True)

    def build(self, checkout, directory, source_revision):
        from common import ExportError, digest_file
        directory = reject_links(directory)
        if directory.exists():
            raise ExportError('runtime_build_directory_exists')
        commands = [
            ['cmake', '-S', str(checkout), '-B', str(directory), '-DBUILD_SHARED_LIBS=OFF',
             '-DLLAMA_CURL=OFF', '-DLLAMA_OPENSSL=OFF', '-DGGML_NATIVE=OFF', '-DGGML_CUDA=OFF',
             '-DGGML_METAL=OFF', '-DLLAMA_BUILD_TESTS=OFF', '-DLLAMA_BUILD_TOOLS=ON', '-DLLAMA_BUILD_EXAMPLES=ON'],
            ['cmake', '--build', str(directory), '--config', 'Release', '--target', 'llama-completion', '--parallel', '6'],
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
        executable = reject_links(directory / 'bin/llama-completion')
        if not executable.is_file():
            raise ExportError('built_runtime_missing')
        return executable, {'source_revision': source_revision,
                            'executable_sha256': digest_file(executable, 1_000_000_000)['sha256'],
                            'cmake_cache_sha256': digest_file(directory / 'CMakeCache.txt', 10_000_000)['sha256'],
                            'build': 'fresh-cmake-wsl2-cpu-static-completion; not a redistributed runtime'}

    def compare(self, directory, executable, build_record, current_check):
        from common import ExportError, digest_file
        hashes = []
        for name, extra in (('base-f16.gguf', ['--lora', str(directory / 'adapter-f16.gguf')]),
                            ('classifier-f16.gguf', [])):
            current_check()
            if digest_file(executable, 1_000_000_000)['sha256'] != build_record['executable_sha256']:
                raise ExportError('built_runtime_changed')
            command = [str(executable), '-m', str(directory / name), '-p', '1', '-n', '2', '--temp', '0',
                       '--seed', '0', '--ctx-size', '128', '--batch-size', '64', '--threads', '2',
                       '--threads-batch', '2', '--no-conversation', '--simple-io', '--no-display-prompt',
                       '--no-warmup', '--ignore-eos', *extra]
            environment = os.environ.copy()
            environment.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_DATASETS_OFFLINE='1')
            try:
                result = self.run_process(command, timeout=300, environment=environment)
            except (OSError, subprocess.TimeoutExpired):
                raise ExportError('gguf_runtime_load_probe_failed') from None
            if result.returncode or not result.stdout.strip():
                raise ExportError('gguf_runtime_load_probe_failed')
            hashes.append(hashlib.sha256(result.stdout).hexdigest())
        if hashes[0] != hashes[1]:
            raise ExportError('merged_and_adapter_runtime_probe_differ')
        current_check()
        if digest_file(executable, 1_000_000_000)['sha256'] != build_record['executable_sha256']:
            raise ExportError('built_runtime_changed')
        return dict(**build_record, model_load_and_two_token_probe_verified=True,
                    merged_adapter_probe_equal=True, probe_output_sha256=hashes[0],
                    scope='bounded numerical probe only; no classifier-quality measurement')
