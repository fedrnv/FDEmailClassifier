#!/usr/bin/env python3
"""Run each checked private comparison once; retain all partial outcomes."""
import hashlib
import json
import os
import stat
import subprocess
import sys
from pathlib import Path
BASE=Path('/root/fdec282-microbatch-20261205')
MODES=('long-baseline','long-small','short-small')

def save(path,data,initial=False):
    target=path if initial else path.with_suffix('.tmp')
    fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f: f.write((json.dumps(data,sort_keys=True)+'\n').encode('ascii'))
    if not initial: os.replace(target,path)
def run(script,*args):
    return subprocess.run(['/usr/bin/env','-i','PATH=/usr/bin:/bin','LC_ALL=C.UTF-8',
                           '/usr/bin/python3','-I','-B',str(script),*args],stdin=subprocess.DEVNULL,check=False).returncode
def main():
    os.umask(0o077)
    if os.geteuid()!=0: raise RuntimeError('private root required')
    for path in (Path('/root'),BASE):
        info=path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700 or path.resolve(strict=True)!=path:
            raise RuntimeError('invalid private root')
    if os.path.lexists(BASE/'__pycache__'): raise RuntimeError('unexpected bytecode cache')
    helper=BASE/'unit_state.py'; info=helper.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o022 or hashlib.sha256(helper.read_bytes().replace(b'\r\n',b'\n')).hexdigest()!='9511bf00db19da4a1095f5de9b83cd93f908ea20609fa9fae84cebe329f456bc':
        raise RuntimeError('unit-state helper mismatch')
    sys.path.insert(0,str(BASE)); from unit_state import terminal
    target=BASE/'comparison-progress.json'; result={'phase':'running','modes':[],'real_mail':False}
    save(target,result,initial=True)
    if run(BASE/'verify_runtime.py')!=0 or run(BASE/'verify_harness.py')!=0:
        result['phase']='runtime_before_failed'; save(target,result); return 1
    for mode in MODES:
        root=BASE/('compare-'+mode)
        if run(root/'verify_inputs.py','--before')!=0:
            result.update({'phase':'before_verification_failed','failed_mode':mode}); save(target,result); return 1
    left=json.loads((BASE/'compare-long-baseline/verification-before-final.json').read_bytes())
    right=json.loads((BASE/'compare-long-small/verification-before-final.json').read_bytes())
    if left.get('corpus_sha256')!=right.get('corpus_sha256') or left.get('manifest_sha256')!=right.get('manifest_sha256'):
        result['phase']='long_input_binding_failed'; save(target,result); return 1
    if run(BASE/'run_token_check.py')!=0:
        result['phase']='token_check_failed_or_reconciliation_required'; save(target,result); return 1
    token=BASE/'token-counts.json'; info=token.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077: raise RuntimeError('invalid token report')
    result['token_report_sha256']=hashlib.sha256(token.read_bytes()).hexdigest(); save(target,result)
    if run(BASE/'verify_token_build.py','--after')!=0:
        result['phase']='token_build_after_verification_failed'; save(target,result); return 1
    failed=False
    for mode in MODES:
        root=BASE/('compare-'+mode); info=root.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o700 or root.resolve(strict=True)!=root:
            raise RuntimeError('invalid comparison root')
        entry={'mode':mode,'phase':'running'}; result['modes'].append(entry); save(target,result)
        steps=((BASE/'verify_runtime.py',()),(BASE/'verify_harness.py',()),(root/'run_preflight.py',()),(root/'run_cases.py',()))
        for script,args in steps:
            status=run(script,*args)
            if script.name=='run_preflight.py':
                terminal_all=all(terminal('fdec282-case-'+mode+'-preflight-'+fmt) for fmt in ('F16','Q8','Q4'))
                if status==0 and not terminal_all:
                    entry.update({'phase':'reconciliation_required','failed_step':script.name,'exit_code':status})
                    result['phase']='stopped'; save(target,result); return 1
            if script.name=='run_cases.py':
                matrix=root/'matrix-summary.json'
                if not matrix.is_file():
                    entry.update({'phase':'reconciliation_required','failed_step':script.name,'exit_code':status})
                    result['phase']='stopped'; save(target,result); return 1
                info=matrix.lstat()
                if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or stat.S_IMODE(info.st_mode)&0o077: raise RuntimeError('invalid matrix')
                phase=json.loads(matrix.read_bytes()).get('phase')
                if phase not in ('complete','completed_with_failures'):
                    entry.update({'phase':'reconciliation_required','matrix_phase':phase,'exit_code':status})
                    result['phase']='stopped'; save(target,result); return 1
                if status==0 and phase!='complete' or status!=0 and phase=='complete': raise RuntimeError('matrix status mismatch')
            if status!=0:
                entry.update({'phase':'failed','failed_step':script.name,'exit_code':status})
                if script.name=='run_preflight.py':
                    entry['phase']='reconciliation_required'
                failed=True; save(target,result)
                # Only a completed case matrix is eligible for after-verification.
                if script.name!='run_cases.py': result['phase']='stopped'; save(target,result); return 1
                break
        if run(root/'verify_inputs.py','--after')!=0 or run(BASE/'verify_runtime.py')!=0 or run(BASE/'verify_harness.py')!=0:
            entry['phase']='after_verification_failed'; result['phase']='stopped'; save(target,result); return 1
        if entry['phase']=='running': entry['phase']='complete'
        save(target,result); print(mode,entry['phase'],flush=True)
    if run(BASE/'verify_build.py','--after')!=0 or run(BASE/'verify_runtime.py')!=0:
        result['phase']='build_after_verification_failed'; save(target,result); return 1
    result['phase']='completed_with_failures' if failed else 'complete'; save(target,result)
    return int(failed)
if __name__=='__main__': raise SystemExit(main())
