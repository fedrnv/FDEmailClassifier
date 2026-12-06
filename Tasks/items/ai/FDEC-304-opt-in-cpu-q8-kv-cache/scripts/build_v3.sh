#!/usr/bin/env bash
# Build two isolated synthetic-only CPU test executables; no model is loaded.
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
python3 -B "$root/check_staging_v3.py"
features=llama-cpp-shared-lora,llama-cpp-avx2,llama-cpp-small-ubatch,synthetic-fixtures
for mode in baseline q8; do
  selected="$features"
  if [[ "$mode" == q8 ]]; then selected="$features,llama-cpp-q8-kv-cache"; fi
  cargo test --release --locked --offline -p fdemailclassifier-core --lib \
    --features "$selected" --no-run -j 2 --message-format=json \
    > "$root/build-$mode.jsonl" 2> "$root/build-$mode.stderr"
  python3 - "$root/build-$mode.jsonl" "$root/binary-$mode.txt" <<'PY'
import json,os,sys
from pathlib import Path
rows=[json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines()]
values=[r['executable'] for r in rows if r.get('reason')=='compiler-artifact' and r.get('profile',{}).get('test') and r.get('target',{}).get('name')=='fdemailclassifier_core' and r.get('executable')]
if len(values)!=1: raise RuntimeError('ambiguous test binary')
fd=os.open(sys.argv[2],os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,'w',encoding='utf-8') as file: file.write(values[0]+'\n'); file.flush(); os.fsync(file.fileno())
PY
done
python3 -B "$root/check_staging_v3.py"
printf '%s\n' 'Both synthetic CPU test builds completed.'
