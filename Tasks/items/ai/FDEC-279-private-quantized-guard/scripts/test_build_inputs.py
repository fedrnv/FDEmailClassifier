#!/usr/bin/env python3
"""Exercise private build input rejection without using a model identity."""
import os
import subprocess
from pathlib import Path

ROOT=Path('/root/fdec279-private-v3-20261205')
CHECK=ROOT/'build-script-check'
os.umask(0o077)
valid=ROOT/'synthetic-v3c-guard-valid.txt'
valid.write_text('fdec-private-guard/v1\ngeneral '+'1'*64+'\n',encoding='ascii')
invalid=ROOT/'synthetic-v3c-guard-invalid.txt'; invalid.write_text('bad\n',encoding='ascii')
permissive=ROOT/'synthetic-v3c-guard-permissive.txt'; permissive.write_text(valid.read_text(),encoding='ascii'); permissive.chmod(0o644)
link=ROOT/'synthetic-v3c-guard-link'; link.symlink_to(valid)
unsafe_target=ROOT/'synthetic-v3c-unsafe-target'; unsafe_target.mkdir(mode=0o755); unsafe_target.chmod(0o755)
output=ROOT/'target/synthetic-v3c-out'; output.mkdir(mode=0o700)
unsafe_parent=ROOT/'synthetic-v3c-unsafe-parent'; unsafe_parent.mkdir(mode=0o777); unsafe_parent.chmod(0o777)
unsafe_input=unsafe_parent/'input'; unsafe_input.write_text(valid.read_text(),encoding='ascii')
linked_parent=ROOT/'synthetic-v3c-linked-parent'; linked_parent.symlink_to(ROOT, target_is_directory=True)
wrong_owner=ROOT/'synthetic-v3c-wrong-owner'; wrong_owner.write_text(valid.read_text(),encoding='ascii'); os.chown(wrong_owner,65534,65534)
hard_source=ROOT/'synthetic-v3c-hard-source'; hard_source.write_text(valid.read_text(),encoding='ascii')
hard_link=ROOT/'synthetic-v3c-hard-link'; os.link(hard_source,hard_link)
output_link=ROOT/'target/synthetic-v3c-output-link'; output_link.symlink_to(output,target_is_directory=True)
generated_dir=ROOT/'target/synthetic-v3c-output-file'; generated_dir.mkdir(mode=0o700)
(generated_dir/'private_guard_identities.rs').symlink_to(valid)
input_fifo=ROOT/'synthetic-v3c-input-fifo'; os.mkfifo(input_fifo,0o600)
fifo_dir=ROOT/'target/synthetic-v3c-output-fifo'; fifo_dir.mkdir(mode=0o700)
os.mkfifo(fifo_dir/'private_guard_identities.rs',0o600)
base={'PATH':'/usr/bin:/bin','CARGO_FEATURE_LLAMA_CPP':'1','CARGO_CFG_TARGET_OS':'linux',
      'CARGO_TARGET_DIR':str(ROOT/'target'),'OUT_DIR':str(output)}
cases=[('missing',{'FDEC_PRIVATE_GUARD_FILE':str(ROOT/'absent-guard.txt')},'private guard input unavailable'),
       ('malformed',{'FDEC_PRIVATE_GUARD_FILE':str(invalid)},'invalid private guard input'),
       ('permissions',{'FDEC_PRIVATE_GUARD_FILE':str(permissive)},'owner-only regular file'),
       ('symlink',{'FDEC_PRIVATE_GUARD_FILE':str(link)},'private guard input unavailable'),
       ('parent-symlink',{'FDEC_PRIVATE_GUARD_FILE':str(linked_parent/'synthetic-v3c-guard-valid.txt')},'directory chain is not trusted'),
       ('parent-writable',{'FDEC_PRIVATE_GUARD_FILE':str(unsafe_input)},'directory chain is not trusted'),
       ('wrong-owner',{'FDEC_PRIVATE_GUARD_FILE':str(wrong_owner)},'owner-only regular file'),
       ('hard-link',{'FDEC_PRIVATE_GUARD_FILE':str(hard_link)},'owner-only regular file'),
       ('output-symlink',{'FDEC_PRIVATE_GUARD_FILE':str(valid),'OUT_DIR':str(output_link)},'directory chain is not trusted'),
       ('output-file-symlink',{'FDEC_PRIVATE_GUARD_FILE':str(valid),'OUT_DIR':str(generated_dir)},'private build output unavailable'),
       ('input-fifo',{'FDEC_PRIVATE_GUARD_FILE':str(input_fifo)},'owner-only regular file'),
       ('output-fifo',{'FDEC_PRIVATE_GUARD_FILE':str(valid),'OUT_DIR':str(fifo_dir)},'private build output unavailable'),
       ('relative',{'FDEC_PRIVATE_GUARD_FILE':'relative.txt'},'absolute path'),
       ('unsafe-target',{'FDEC_PRIVATE_GUARD_FILE':str(valid),'CARGO_TARGET_DIR':str(unsafe_target)},'owner-only target directory'),
       ('empty',{'FDEC_PRIVATE_GUARD_FILE':''},'absolute path'),
       ('backend-disabled',{'FDEC_PRIVATE_GUARD_FILE':str(valid),'CARGO_FEATURE_LLAMA_CPP':None},'require the Linux native CPU backend')]
for name,overrides,expected in cases:
    env=base.copy()
    for key,value in overrides.items():
        if value is None: env.pop(key,None)
        else: env[key]=value
    result=subprocess.run([str(CHECK)],env=env,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,check=False)
    if result.returncode==0 or expected.encode() not in result.stderr or b'1'*64 in result.stderr or b'1'*64 in result.stdout:
        raise RuntimeError('invalid build-input rejection: '+name)
print('PASS: sixteen invalid private build inputs failed closed without printing identities.')
