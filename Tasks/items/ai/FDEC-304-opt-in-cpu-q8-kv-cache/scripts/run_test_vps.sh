#!/usr/bin/env bash
# Run one prebuilt CPU technical case; no selected or private model is used.
set -euo pipefail
umask 077
ulimit -c 0
root=/root/fdec304-q8kv-20261206
mode=${1:?expected baseline or q8}
[[ "$mode" == baseline || "$mode" == q8 ]] || exit 2
export FDEC_TEST_GGUF=/root/fdec-linux-build-20261204/random-qwen.gguf
export FDEC_TEST_NONCAUSAL_GGUF=/root/fdec282-microbatch-20261205/random-qwen-noncausal.gguf
export FDEC_TEST_LORA_833=/root/fdec283-adapter-20261206/technical-adapters-v1/adapter-833.gguf
export FDEC_TEST_LORA_1234=/root/fdec283-adapter-20261206/technical-adapters-v1/adapter-1234.gguf
binary=$(python3 - "$root" "$mode" <<'PY'
import hashlib,json,os,sys
from pathlib import Path
root=Path(sys.argv[1]); mode=sys.argv[2]
record=json.loads((root/'build-terminal.json').read_bytes())
item=record['binaries'][mode]; binary=Path(item['path'])
if record.get('phase')!='complete' or root/'target' not in binary.parents or hashlib.sha256(binary.read_bytes()).hexdigest()!=item['sha256']:
 raise RuntimeError('test binary identity mismatch')
fixtures={
 'FDEC_TEST_GGUF':'734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6',
 'FDEC_TEST_NONCAUSAL_GGUF':'7b22fae0c04211255b8d7db3fcc7665eafd0bebf1e275a04263f358ab13abe3f',
 'FDEC_TEST_LORA_833':'17cf25ee018168a3db7ea4b8d0fb0db45963840a901e9f59037beb03b51234c3',
 'FDEC_TEST_LORA_1234':'ef3ce71273e3c9e45ebcdb778a6bd6fd2dfc1f2e403fabe9481dbe3bdf088f45',
}
for name,digest in fixtures.items():
 with Path(os.environ[name]).open('rb') as file:
  if hashlib.file_digest(file,'sha256').hexdigest()!=digest: raise RuntimeError('technical fixture changed')
print(binary)
PY
)
[[ ! -e "$root/case-$mode.log" && ! -e "$root/time-$mode.txt" ]] || exit 3
/usr/bin/time -v -o "$root/time-$mode.txt" "$binary" \
  inference::native::shared_tests::cpu_kv_cache_observation_and_security_boundaries \
  --exact --ignored --nocapture --test-threads=1 > "$root/case-$mode.log" 2>&1
grep -q '1 passed; 0 failed' "$root/case-$mode.log"
python3 - "$root/cgroup-$mode.json" <<'PY'
import json,os,sys
from pathlib import Path
line=Path('/proc/self/cgroup').read_text().strip()
if not line.startswith('0::/system.slice/fdec304-case-'): raise RuntimeError('unexpected test cgroup')
group=Path('/sys/fs/cgroup')/line[4:]
events={k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
if any(events.get(k)!=0 for k in ('max','oom','oom_kill')): raise RuntimeError('test memory limit event')
record={'group':str(group),'peak_bytes':int((group/'memory.peak').read_text()),'events':events}
fd=os.open(sys.argv[1],os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,'w',encoding='ascii') as file: json.dump(record,file,sort_keys=True); file.flush(); os.fsync(file.fileno())
PY
printf '%s\n' "Technical $mode case completed."
