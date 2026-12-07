#!/usr/bin/env bash
# Default-denial control on the public random Q5 fixture; no selected weights.
set -euo pipefail
umask 077
ulimit -c 0
root=/root/fdec313-q5-adaptive-v2-20261207
test "$#" -eq 1
[[ "$1" =~ ^[0-9a-f]{64}$ ]]
parser="$root/technical-denial-parser.py"
test -f "$parser" && test ! -L "$parser"
test "$(stat -c %u "$parser")" = 0 && test "$(stat -c %a "$parser")" = 600
test "$(sha256sum "$parser" | cut -d ' ' -f 1)" = "$1"
test ! -e "$root/technical-denial-v1.log"
test ! -e "$root/technical-denial-v1.json"
cd "$root/source"
sha256sum --check "$root/transformed.sha256"
sha256sum --check "$root/inputs.sha256"
sha256sum --check "$root/technical-binary.sha256"
sha256sum --check /root/fdec311-worker-recheck-20261206/fixtures.sha256
q5=/root/fdec295-q5-worker-20261206/technical-v2-q5.gguf
test "$(sha256sum "$q5" | cut -d ' ' -f 1)" = 84c306c5b499708a7347c0f16bd82db3501321636448c512dbc7bf704e4208d8
export FDEC_TEST_Q5="$q5"
export FDEC_TEST_GGUF=/root/fdec-linux-build-20261204/random-qwen.gguf
export FDEC_TEST_LORA_833=/root/fdec283-adapter-20261206/technical-adapters-v2/adapter-833.gguf
export FDEC_TEST_LORA_1234=/root/fdec283-adapter-20261206/technical-adapters-v2/adapter-1234.gguf
export TMPDIR="$root/tmp"
shopt -s nullglob
binaries=()
for path in "$root"/target/release/deps/fdemailclassifier_core-*; do
    if [[ -f "$path" && -x "$path" ]]; then binaries+=("$path"); fi
done
test "${#binaries[@]}" = 1
"${binaries[0]}" --exact 'models::selected::tests::shared_binding_tests::quantized_native_tests::q5_shared_roles_open_but_deny_unqualified_operations' --ignored --test-threads=1 > "$root/technical-denial-v1.log" 2>&1
python3 -I -B "$parser" "$root/technical-denial-v1.log" "$root/technical-denial-v1.json"
test "$(sha256sum "$parser" | cut -d ' ' -f 1)" = "$1"
sha256sum --check "$root/technical-binary.sha256"
sha256sum --check "$root/transformed.sha256"
sha256sum --check "$root/inputs.sha256"
sha256sum --check /root/fdec311-worker-recheck-20261206/fixtures.sha256
test "$(sha256sum "$q5" | cut -d ' ' -f 1)" = 84c306c5b499708a7347c0f16bd82db3501321636448c512dbc7bf704e4208d8
printf 'Random Q5 default-denial control passed.\n'
