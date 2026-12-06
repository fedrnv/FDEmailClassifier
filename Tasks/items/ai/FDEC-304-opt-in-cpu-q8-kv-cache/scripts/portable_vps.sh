#!/usr/bin/env bash
# Verify the portable CPU mode and Python feature on synthetic fixtures.
set -euo pipefail
umask 077
ulimit -c 0
root=/root/fdec304-q8kv-v3-20261206
cd "$root/source"
export PATH=/root/fdec-linux-build-20261204/rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin:/usr/bin:/bin
export CARGO_HOME=/root/fdec-linux-build-20261204/cargo
export RUSTUP_HOME=/root/fdec-linux-build-20261204/rustup
export CARGO_TARGET_DIR="$root/target"
export FDEC_LLAMA_CPP_DIR=/root/fdec-linux-build-20261204/llama
export CARGO_NET_OFFLINE=true
export PYO3_PYTHON=/root/fdec267-quantization-20261205/venv/bin/python
python3 -B "$root/check_staging_v3.py"
cargo test --release --locked --offline -p fdemailclassifier-core --lib -j 2 --no-run \
  --features llama-cpp-shared-lora,llama-cpp-small-ubatch,synthetic-fixtures,llama-cpp-q8-kv-cache \
  --message-format=json > "$root/portable-build.jsonl" 2> "$root/portable-build.stderr"
binary=$(python3 - "$root/portable-build.jsonl" <<'PY'
import json,sys
from pathlib import Path
rows=[json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines()]
values=[r['executable'] for r in rows if r.get('reason')=='compiler-artifact' and r.get('profile',{}).get('test') and r.get('target',{}).get('name')=='fdemailclassifier_core' and r.get('executable')]
if len(values)!=1: raise RuntimeError('ambiguous portable test binary')
print(values[0])
PY
)
export FDEC_TEST_GGUF=/root/fdec-linux-build-20261204/random-qwen.gguf
export FDEC_TEST_NONCAUSAL_GGUF=/root/fdec282-microbatch-20261205/random-qwen-noncausal.gguf
export FDEC_TEST_LORA_833=/root/fdec283-adapter-20261206/technical-adapters-v1/adapter-833.gguf
export FDEC_TEST_LORA_1234=/root/fdec283-adapter-20261206/technical-adapters-v1/adapter-1234.gguf
export FDEC_TEST_Q8_1024=/root/fdec292-bound-roles-20261206/technical-encoder-1024.gguf
export FDEC_TEST_LORA_833_1024=/root/fdec292-bound-roles-20261206/technical-adapter-833-1024.gguf
export FDEC_TEST_LORA_1234_1024=/root/fdec292-bound-roles-20261206/technical-adapter-1234-1024.gguf
export FDEC_TEST_WIDE_NONCAUSAL=/root/fdec304-q8kv-20261206/random-wide-noncausal.gguf
export FDEC_TEST_NO_KV_GGUF=/root/fdec304-q8kv-v2-20261206/random-bert-no-kv.gguf
export FDEC304_OUTPUT="$root/portable-case.json"
for test in cpu_kv_cache_observation_and_security_boundaries cpu_q8_cache_rejects_real_no_kv_context wide_cpu_kv_cache_preserves_boundaries_and_records_drift; do
  "$binary" "inference::native::shared_tests::$test" --exact --ignored --nocapture --test-threads=1 \
    > "$root/portable-$test.log" 2>&1
  grep -q '1 passed; 0 failed' "$root/portable-$test.log"
done
cargo build --release --locked --offline --manifest-path bindings/python/Cargo.toml -j 2 \
  --features native-cpu-q8-kv-cache > "$root/python-build.out" 2> "$root/python-build.stderr"
python3 -B "$root/check_staging_v3.py"
python3 - "$root/portable-cgroup.json" <<'PY'
import json,os,sys
from pathlib import Path
line=Path('/proc/self/cgroup').read_text().strip()
if line!='0::/system.slice/fdec304-portable.service': raise RuntimeError('unexpected portable unit')
group=Path('/sys/fs/cgroup')/line[4:]
events={k:int(v) for k,v in (line.split() for line in (group/'memory.events').read_text().splitlines())}
if any(events.get(k)!=0 for k in ('max','oom','oom_kill')): raise RuntimeError('portable resource event')
fd=os.open(sys.argv[1],os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,'w',encoding='ascii') as f:
 json.dump({'peak_bytes':int((group/'memory.peak').read_text()),'events':events},f,sort_keys=True); f.flush(); os.fsync(f.fileno())
PY
printf '%s\n' 'Portable synthetic CPU tests and Python native feature build passed.'
