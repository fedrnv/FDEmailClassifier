#!/usr/bin/env bash
# One isolated CPU build and synthetic probe, or an ordinary-library build.
set -euo pipefail
umask 077
ulimit -c 0
root=/root/fdec307-q5k-20261206-v2
mode=${1:?expected default, qualified, or normal}
[[ "$mode" == default || "$mode" == qualified || "$mode" == normal ]] || exit 2
cd "$root/source"
export PATH=/root/fdec-linux-build-20261204/rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin:/usr/bin:/bin
export CARGO_HOME=/root/fdec-linux-build-20261204/cargo
export RUSTUP_HOME=/root/fdec-linux-build-20261204/rustup
export CARGO_TARGET_DIR="$root/target-$mode"
export FDEC_LLAMA_CPP_DIR=/root/fdec-linux-build-20261204/llama
export CMAKE_BUILD_PARALLEL_LEVEL=2 CARGO_BUILD_JOBS=2 LC_ALL=C.UTF-8
export TMPDIR="$root/tmp-$mode" FDEC307_MODE="$mode"
export FDEC307_F16="$root/random-f16-wide.gguf" FDEC307_Q5="$root/random-q5k-wide.gguf"
export FDEC307_ADAPTER_833=/root/fdec292-bound-roles-20261206/technical-adapter-833-1024.gguf
export FDEC307_ADAPTER_1234=/root/fdec292-bound-roles-20261206/technical-adapter-1234-1024.gguf
[[ "$(sha256sum "$root/source.sha256" | cut -d' ' -f1)" == a7df51efebdd3b57e87b93aa0ed36f3590c96e97694f06aa6555954a7f641854 ]]
[[ "$(sha256sum "$root/fixtures.sha256" | cut -d' ' -f1)" == ec0900660a67ac1101475a1442f1ef0c529e257eea277c83baa3cf1b148f5d6c ]]
[[ "$(sha256sum "$root/check_probe.py" | cut -d' ' -f1)" == cfb88e23df1595c254ddeb62b4bbb102513b859cfe4f2cef860a760ff6ec89e2 ]]
unset FDEC_PRIVATE_SHARED_GUARD_FILE
if [[ "$mode" == qualified ]]; then
    export FDEC_PRIVATE_SHARED_GUARD_FILE="$root/technical-guard.txt"
fi
[[ -d "$CARGO_TARGET_DIR" && -z "$(find "$CARGO_TARGET_DIR" -mindepth 1 -print -quit)" ]]
inventory() {
    python3 -I -B - "$root" <<'PY'
from pathlib import Path
import sys
root=Path(sys.argv[1]); source=root/'source'
expected=set()
for line in (root/'source.sha256').read_text().splitlines():
 digest,sep,path=line.partition('  ')
 if not sep or len(digest)!=64 or not path or path in expected: raise RuntimeError('invalid source manifest')
 expected.add(path)
actual=set()
for path in source.rglob('*'):
 if path.is_symlink(): raise RuntimeError('unexpected source link')
 if path.is_file(): actual.add(path.relative_to(source).as_posix())
if actual != expected: raise RuntimeError('unexpected source inventory')
PY
}
python3 -I -B - "$mode" <<'PY'
import errno,os,pathlib,socket,stat,sys
mode=sys.argv[1]; line=pathlib.Path('/proc/self/cgroup').read_text().strip()
if line != '0::/system.slice/fdec307-'+mode+'.service': raise RuntimeError('wrong unit')
group=pathlib.Path('/sys/fs/cgroup')/line[4:]
if int((group/'memory.max').read_text())>9*1024**3 or (group/'memory.swap.max').read_text().strip()!='0': raise RuntimeError('wrong memory limits')
q,p=map(int,(group/'cpu.max').read_text().split())
if q>2*p or int((group/'pids.max').read_text())>128: raise RuntimeError('wrong CPU or task limit')
if os.stat('/proc/self/ns/net').st_ino==os.stat('/proc/1/ns/net').st_ino: raise RuntimeError('network namespace')
for family in (socket.AF_INET,socket.AF_INET6,socket.AF_UNIX,socket.AF_NETLINK,socket.AF_PACKET):
 for kind in (socket.SOCK_STREAM,socket.SOCK_DGRAM):
  try: candidate=socket.socket(family,kind)
  except OSError as exc:
   if exc.errno not in (errno.EPERM,errno.EACCES,errno.EAFNOSUPPORT): raise
  else: candidate.close(); raise RuntimeError('socket allowed')
for fd in pathlib.Path('/proc/self/fd').iterdir():
 try:
  if stat.S_ISSOCK(fd.stat().st_mode): raise RuntimeError('inherited socket')
 except FileNotFoundError: pass
PY
inventory
sha256sum --quiet --check "$root/source.sha256"
sha256sum --quiet --check "$root/fixtures.sha256"
/usr/bin/python3 -I -B /root/fdec283-adapter-20261206/clean_gguf.py verify
features=llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch
if [[ "$mode" == normal ]]; then
    cargo build --offline --locked --release -p fdemailclassifier-core --features "$features" --lib
    python3 -I -B - "$CARGO_TARGET_DIR" <<'PY'
from pathlib import Path
import sys
target=Path(sys.argv[1]); library=target/'release/libfdemailclassifier_core.rlib'
data=library.read_bytes()
for marker in (b'fdec307_q5_take_nodes',b'FDEC307 synthetic',b'82375ce4e708eac9cb5e33c70872a0b2a724b3db6b60d8b5df13a071c7b6b9da'):
 if marker in data: raise RuntimeError('test-only data in normal library')
caches=list((target/'release/build').glob('fdemailclassifier-core-*/out/fdec-native-build/CMakeCache.txt'))
if len(caches)!=1 or 'FDEC_SHARED_TEST_COUNTERS:BOOL=OFF\n' not in caches[0].read_text(): raise RuntimeError('test counters enabled')
print('PASS: ordinary library excludes synthetic observer and tuple')
PY
else
    set -o noclobber
    cargo test --offline --locked --release -p fdemailclassifier-core --features "$features,synthetic-fixtures" --lib fdec307_q5_k_native_observation -- --ignored --nocapture --test-threads=1 > "$root/$mode-probe.stdout" 2> "$root/$mode-probe.stderr"
    python3 -I -B "$root/check_probe.py" "$root" "$mode"
fi
inventory
sha256sum --quiet --check "$root/source.sha256"
sha256sum --quiet --check "$root/fixtures.sha256"
/usr/bin/python3 -I -B /root/fdec283-adapter-20261206/clean_gguf.py verify
python3 -I -B - "$mode" <<'PY'
import hashlib,json,os,pathlib,sys
mode=sys.argv[1]; root=pathlib.Path('/root/fdec307-q5k-20261206-v2')
group=pathlib.Path('/sys/fs/cgroup/system.slice')/('fdec307-'+mode+'.service')
events=dict(x.split() for x in (group/'memory.events').read_text().splitlines())
if any(events.get(k)!='0' for k in ('max','oom','oom_kill')): raise RuntimeError('resource event')
def sha(path):
 with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
record={'phase':'complete','mode':mode,'source_manifest':sha(root/'source.sha256'),
        'fixture_manifest':sha(root/'fixtures.sha256'),'runner':sha(root/'run_native.sh'),
        'memory_events':events,'memory_peak':int((group/'memory.peak').read_text())}
if mode!='normal':
 record['probe_stdout']=sha(root/(mode+'-probe.stdout')); record['probe_stderr']=sha(root/(mode+'-probe.stderr'))
else:
 record['library']=sha(root/'target-normal/release/libfdemailclassifier_core.rlib')
fd=os.open(root/(mode+'-result.json'),os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,'w') as f: json.dump(record,f,sort_keys=True);f.flush();os.fsync(f.fileno())
print('PASS: no memory maximum or OOM event')
PY
