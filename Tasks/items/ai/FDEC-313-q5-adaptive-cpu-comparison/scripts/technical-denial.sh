#!/usr/bin/env bash
# Default-denial control on the public random Q5 fixture; no selected weights.
set -euo pipefail
set -C
umask 077
ulimit -c 0
root=/root/fdec313-q5-adaptive-v2-20261207
test "$#" -eq 1
[[ "$1" =~ ^[0-9a-f]{64}$ ]]
parser="$root/technical-denial-parser-v2.py"
test -f "$parser" && test ! -L "$parser"
test "$(stat -c %u "$parser")" = 0 && test "$(stat -c %a "$parser")" = 600
test "$(sha256sum "$parser" | cut -d ' ' -f 1)" = "$1"
test ! -e "$root/technical-denial-v2.log"
test ! -e "$root/technical-denial-v2.json"
test ! -L "$root/technical-denial-v2.log"
test ! -L "$root/technical-denial-v2.json"
binary="$root/target/release/deps/fdemailclassifier_core-18b92cc851df6a3b"
pin() {
    local path="$1" expected="$2" mode
    test -f "$path" && test ! -L "$path" && test "$(stat -c %u "$path")" = 0
    mode=$(stat -c %a "$path")
    (( (8#$mode & 8#022) == 0 ))
    test "$(sha256sum "$path" | cut -d ' ' -f 1)" = "$expected"
}
pin_sources() {
    pin "$binary" 6727b761b22e5a31d40b8d810de76697180cbb4add311a23ccda1c5c5597977c
    pin "$root/technical-binary.sha256" 0315fdad59cc3c8546440bc6adf433e748f932ae0473ae47fcd9b23220d07fca
    pin "$root/transformed.sha256" 40f4a49e98da17f8ab9f3a9989fef6628dde3f08dc16f7b40bab04b6c3909387
    pin "$root/inputs.sha256" f0b5debc24eab061911267334f37833d2ee642d69d5466578ea3d45cc049b00f
    pin /root/fdec311-worker-recheck-20261206/fixtures.sha256 bb32fb9e3f3d06e54a0667132e6125ecd42a62f131e44b3db2c4e21190754e90
}
cd "$root/source"
pin_sources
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
"$binary" --exact 'models::selected::tests::shared_binding_tests::quantized_native_tests::q5_shared_roles_open_but_deny_unqualified_operations' --ignored --test-threads=1 > "$root/technical-denial-v2.log" 2>&1
python3 -I -B "$parser" "$root/technical-denial-v2.log" "$root/technical-denial-v2.json"
test "$(sha256sum "$parser" | cut -d ' ' -f 1)" = "$1"
sha256sum --check "$root/technical-binary.sha256"
sha256sum --check "$root/transformed.sha256"
sha256sum --check "$root/inputs.sha256"
sha256sum --check /root/fdec311-worker-recheck-20261206/fixtures.sha256
test "$(sha256sum "$q5" | cut -d ' ' -f 1)" = 84c306c5b499708a7347c0f16bd82db3501321636448c512dbc7bf704e4208d8
pin_sources
printf 'Random Q5 default-denial control passed.\n'
