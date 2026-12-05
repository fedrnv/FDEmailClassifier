#!/usr/bin/env python3
"""Exercise fail-closed controller and private-output behavior on fake data."""
import os
import sys
import tempfile
from pathlib import Path
ROOT=Path('/root/fdec280-full-v4-20261205')
if os.path.lexists(ROOT/'__pycache__'): raise RuntimeError('unexpected harness bytecode cache')
sys.path.insert(0,str(ROOT))
from full_case import WRAPPER_SHA, initial_save, save, secure_output_directory
from run_cases import summarize_case, validate_before

base={'format':'F16','phase':'complete','observations':[{'outcome':'schema_valid'} for _ in range(24)],
      'cgroup_peak_bytes':100,'memory_events':{'oom':0,'oom_kill':0,'max':0}}
row,failed=summarize_case('F16',base,0)
assert not failed and row['schema_valid']==24 and row['errors']==0
errors=dict(base,observations=[{'outcome':'error'} for _ in range(24)])
row,failed=summarize_case('F16',errors,0)
assert failed and row['errors']==24 and row['schema_valid']==0
assert summarize_case('F16',dict(base,observations=base['observations'][:15]),0)[1]
assert summarize_case('F16',dict(base,memory_events={'oom':1,'oom_kill':0,'max':1}),0)[1]
assert summarize_case('F16',dict(base,cgroup_metrics_unavailable=True),0)[1]
row,failed=summarize_case('F16',dict(base,memory_events={'oom':0,'oom_kill':0,'max':2}),0)
assert not failed and row['memory_max_events']==2
try: summarize_case('Q8',base,0)
except RuntimeError: pass
else: raise RuntimeError('wrong format accepted')
manifests={'F16':'a','Q8':'b','Q4':'c'}
before={'stage':'before','phase':'complete','corpus_sha256':'corpus','runtime_sha256':'runtime',
        'wrapper_raw_sha256':'wrapper','wrapper_normalized_sha256':WRAPPER_SHA,'manifest_sha256':manifests}
validate_before(before,'corpus','runtime','wrapper',WRAPPER_SHA,manifests)
for altered in (dict(before,corpus_sha256='wrong'),dict(before,runtime_sha256='wrong'),
                dict(before,wrapper_raw_sha256='wrong'),dict(before,wrapper_normalized_sha256='wrong'),
                dict(before,manifest_sha256={'F16':'wrong'}),dict(before,phase='failed')):
    try: validate_before(altered,'corpus','runtime','wrapper',WRAPPER_SHA,manifests)
    except RuntimeError: pass
    else: raise RuntimeError('invalid before verification accepted')

with tempfile.TemporaryDirectory(prefix='test-output-',dir=ROOT) as temp:
    root=Path(temp); cases=root/'cases'; cases.mkdir(mode=0o700)
    secure_output_directory(root)
    path=cases/'probe.json'; initial_save(path,{'ok':True})
    try: initial_save(path,{'bad':True})
    except FileExistsError: pass
    else: raise RuntimeError('existing initial output overwritten')
    victim=cases/'victim'; victim.write_text('unchanged',encoding='ascii')
    (cases/'probe.tmp').symlink_to(victim)
    try: save(path,{'bad':True})
    except FileExistsError: pass
    else: raise RuntimeError('temporary symlink accepted')
    assert victim.read_text(encoding='ascii')=='unchanged'
    cases.chmod(0o755)
    try: secure_output_directory(root)
    except RuntimeError: pass
    else: raise RuntimeError('unsafe output directory accepted')
    cases.chmod(0o700)
    renamed=root/'actual-cases'; cases.rename(renamed)
    cases.symlink_to(renamed,target_is_directory=True)
    try: secure_output_directory(root)
    except RuntimeError: pass
    else: raise RuntimeError('symlink output directory accepted')
print('PASS: request errors, partial results, OOM, missing metrics and output protections fail closed.')
