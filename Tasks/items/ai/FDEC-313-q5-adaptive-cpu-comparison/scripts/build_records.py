#!/usr/bin/env python3
"""Validate the private build receipt and bounded artifact declarations."""
import hashlib
import json
import math
import re
from pathlib import PurePosixPath
import private_records

UNIT = 'fdec313-private-build-v1'
ROOT = PurePosixPath('/root/fdec313-q5-adaptive-v2-20261207/private-build-v1')
FEATURES = 'llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,synthetic-fixtures'
LLAMA_REVISION = '29b52d398b294509746ec0a3f28948a3107c0213'


def digest(value):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value) is not None


def verify(receipt_data, build_data, pid, nonce, manifest, invocation, expected_inputs):
    if (type(pid) is not int or not 1 < pid <= 4294967295 or not digest(nonce) or not digest(manifest)
            or not isinstance(invocation, str) or re.fullmatch(r'[0-9a-f]{32}', invocation) is None):
        raise ValueError('invalid build identity')
    build_sha = hashlib.sha256(build_data).hexdigest()
    receipt = json.loads(receipt_data, object_pairs_hook=private_records.unique_object)
    expected = {'schema': 'fdec313-private-build-completion/v1', 'phase': 'complete', 'unit': UNIT,
                'pid': pid, 'nonce': nonce, 'manifest': manifest, 'invocation': invocation, 'build_sha256': build_sha}
    if not isinstance(receipt, dict) or receipt != expected or type(receipt.get('pid')) is not int:
        raise ValueError('build receipt differs')
    build = json.loads(build_data, object_pairs_hook=private_records.unique_object)
    fields = {'schema', 'phase', 'inputs', 'builds', 'features', 'llama_revision', 'system_tools', 'resources'}
    if (not isinstance(build, dict) or set(build) != fields or build['schema'] != 'fdec313-private-build/v1'
            or build['phase'] != 'complete' or not isinstance(expected_inputs, dict) or build['inputs'] != expected_inputs
            or build['features'] != FEATURES or build['llama_revision'] != LLAMA_REVISION
            or not isinstance(build['system_tools'], dict) or not isinstance(build['builds'], dict)
            or set(build['builds']) != {'default', 'private'}):
        raise ValueError('build proof differs')
    resources = build['resources']
    if (not isinstance(resources, dict) or set(resources) != {'memory_events', 'cgroup_peak_bytes'}
            or type(resources['cgroup_peak_bytes']) is not int or resources['cgroup_peak_bytes'] <= 0
            or not isinstance(resources['memory_events'], dict)
            or any(type(resources['memory_events'].get(key)) is not int or resources['memory_events'][key] != 0
                   for key in ('oom', 'oom_kill', 'max'))):
        raise ValueError('build resource proof differs')
    tools = build['system_tools']
    if set(tools) != {'cc', 'c++', 'cmake', 'gmake', 'ar', 'ld', 'git'}:
        raise ValueError('system tool inventory differs')
    for item in tools.values():
        if (not isinstance(item, dict) or set(item) != {'path', 'sha256'} or not digest(item['sha256'])
                or not isinstance(item['path'], str) or PurePosixPath(item['path']).parent != PurePosixPath('/usr/bin')):
            raise ValueError('system tool identity differs')
    artifacts = []
    for mode in ('default', 'private'):
        item = build['builds'][mode]
        if (not isinstance(item, dict) or set(item) != {'binary', 'sha256', 'native', 'log_sha256', 'metrics', 'registry'}
                or not digest(item['sha256']) or not digest(item['log_sha256'])):
            raise ValueError('build artifact record differs')
        if not isinstance(item['binary'], str):
            raise ValueError('invalid build artifact path')
        binary = PurePosixPath(item['binary'])
        if (binary.parent != ROOT / ('target-' + mode) / 'release/deps'
                or re.fullmatch(r'fdemailclassifier_core-[0-9a-f]+', binary.name) is None):
            raise ValueError('build artifact path differs')
        metrics = item['metrics']
        metric_fields = {'outcome', 'returncode', 'elapsed_seconds', 'child_peak_rss_bytes',
                         'child_user_seconds', 'child_system_seconds'}
        if (not isinstance(metrics, dict) or set(metrics) != metric_fields or metrics['outcome'] != 'success'
                or type(metrics['returncode']) is not int or metrics['returncode'] != 0
                or type(metrics['child_peak_rss_bytes']) is not int or metrics['child_peak_rss_bytes'] <= 0
                or any(type(metrics[key]) not in (int, float) or not math.isfinite(metrics[key]) or metrics[key] < 0
                       for key in ('elapsed_seconds', 'child_user_seconds', 'child_system_seconds'))):
            raise ValueError('build child status differs')
        registry = item['registry']
        if (not isinstance(registry, dict) or set(registry) != {'crate_count', 'index_files', 'index_sha256'}
                or type(registry['crate_count']) is not int or registry['crate_count'] <= 0
                or type(registry['index_files']) is not int or registry['index_files'] <= 0
                or not digest(registry['index_sha256'])):
            raise ValueError('offline registry proof differs')
        native = item['native']
        if (not isinstance(native, dict) or set(native) != {'cache', 'cache_sha256', 'flags', 'flags_sha256'}
                or not digest(native['cache_sha256']) or not digest(native['flags_sha256'])):
            raise ValueError('native configuration proof differs')
        if not isinstance(native['cache'], str) or not isinstance(native['flags'], str):
            raise ValueError('invalid native configuration paths')
        cache, flags = PurePosixPath(native['cache']), PurePosixPath(native['flags'])
        expected_prefix = ROOT / ('target-' + mode) / 'release/build'
        if not cache.is_relative_to(expected_prefix):
            raise ValueError('native configuration path differs')
        parts = cache.relative_to(expected_prefix).parts
        if (len(parts) != 4 or re.fullmatch(r'fdemailclassifier-core-[0-9a-f]+', parts[0]) is None
                or parts[1:] != ('out', 'fdec-native-build', 'CMakeCache.txt')
                or flags != cache.parent / 'CMakeFiles/fdec_native.dir/flags.make'):
            raise ValueError('native configuration path differs')
        artifacts.extend(((str(binary), item['sha256']), (str(ROOT / (mode + '-build.log')), item['log_sha256']),
                          (str(cache), native['cache_sha256']), (str(flags), native['flags_sha256'])))
    if build['builds']['default']['registry'] != build['builds']['private']['registry']:
        raise ValueError('paired registry identity differs')
    return {'receipt_sha256': hashlib.sha256(receipt_data).hexdigest(), 'build_sha256': build_sha,
            'artifacts': artifacts, 'system_tools': tools}
