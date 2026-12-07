#!/usr/bin/env bash
# Exercise only the public random Q5 technical fixture on invented text.
set -euo pipefail
umask 077
ulimit -c 0
root=/root/fdec313-q5-adaptive-v2-20261207
test "$#" -eq 1
[[ "$1" =~ ^[0-9a-f]{64}$ ]]
parser="$root/check_technical.py"
test -f "$parser" && test ! -L "$parser"
test "$(stat -c %u "$parser")" = 0 && test "$(stat -c %a "$parser")" = 600
test "$(sha256sum "$parser" | cut -d ' ' -f 1)" = "$1"
work="$root/technical-case"
test ! -e "$work"
mkdir -m 700 "$work"
cd "$root/source"
sha256sum --check "$root/transformed.sha256"
sha256sum --check "$root/inputs.sha256"
sha256sum --check /root/fdec311-worker-recheck-20261206/fixtures.sha256
python3 -I -B - "$work/corpus.json" <<'PY'
import json, os, sys
rows = [{'index': i, 'group': 'invented', 'subject': 'Project reminder',
         'body': 'The scheduled project meeting is tomorrow.'} for i in range(25)]
fd = os.open(sys.argv[1], os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
with os.fdopen(fd, 'w', encoding='utf-8') as file:
    json.dump({'schema': 'fdec-artificial-safety-smoke/v1',
               'source': 'newly_invented', 'rows': rows}, file)
    file.flush()
    os.fsync(file.fileno())
PY
export FDEC313_ROOT="$work" FDEC313_CASE=technical
export FDEC_TEST_GGUF=/root/fdec-linux-build-20261204/random-qwen.gguf
export FDEC_TEST_LORA_833=/root/fdec283-adapter-20261206/technical-adapters-v2/adapter-833.gguf
export FDEC_TEST_LORA_1234=/root/fdec283-adapter-20261206/technical-adapters-v2/adapter-1234.gguf
export FDEC_TEST_Q8_1024=/root/fdec292-bound-roles-20261206/technical-encoder-1024.gguf
export FDEC_TEST_LORA_833_1024=/root/fdec292-bound-roles-20261206/technical-adapter-833-1024.gguf
export FDEC_TEST_LORA_1234_1024=/root/fdec292-bound-roles-20261206/technical-adapter-1234-1024.gguf
export FDEC_TEST_Q5K_1024=/root/fdec307-q5k-20261206-v2/random-q5k-wide.gguf
export TMPDIR="$root/tmp"
shopt -s nullglob
binaries=()
for path in "$root"/target/release/deps/fdemailclassifier_core-*; do
    if [[ -f "$path" && -x "$path" ]]; then binaries+=("$path"); fi
done
if [[ ${#binaries[@]} != 1 ]]; then
    printf 'Expected exactly one technical test binary\n' >&2
    exit 1
fi
binary=${binaries[0]}
sha256sum "$binary" > "$root/technical-binary.sha256"
"$binary" --exact 'models::selected::tests::shared_binding_tests::quantized_native_tests::fdec313_adaptive_context_probe' --ignored --nocapture --test-threads=1 > "$root/technical-general.log" 2>&1
"$binary" --exact 'models::selected::tests::shared_binding_tests::quantized_native_tests::fdec313_q5_security_preflight' --ignored --nocapture --test-threads=1 > "$root/technical-security.log" 2>&1
python3 -I -B "$parser" "$root/technical-general.log" "$root/technical-security.log" "$work/results.jsonl"
test "$(sha256sum "$parser" | cut -d ' ' -f 1)" = "$1"
sha256sum "$root/technical-general.log" "$root/technical-security.log" "$work/results.jsonl" > "$root/technical-output.sha256"
sha256sum --check "$root/technical-binary.sha256"
sha256sum --check "$root/transformed.sha256"
sha256sum --check "$root/inputs.sha256"
sha256sum --check /root/fdec311-worker-recheck-20261206/fixtures.sha256
