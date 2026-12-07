#!/usr/bin/env bash
# Check adaptive CPU worker transitions using only public random fixtures.
set -euo pipefail
set -C
umask 077
ulimit -c 0
root=/root/fdec313-q5-adaptive-v2-20261207
test "$#" -eq 1
[[ "$1" =~ ^[0-9a-f]{64}$ ]]
parser="$root/technical-boundary-parser.py"
binary="$root/target/release/deps/fdemailclassifier_core-18b92cc851df6a3b"
work="$root/technical-boundary-v1"
pin() {
    local path="$1" expected="$2" mode
    test -f "$path" && test ! -L "$path" && test "$(stat -c %u "$path")" = 0
    mode=$(stat -c %a "$path")
    (( (8#$mode & 8#022) == 0 ))
    test "$(sha256sum "$path" | cut -d ' ' -f 1)" = "$expected"
}
pin_sources() {
    pin "$parser" "$1"
    pin "$binary" 6727b761b22e5a31d40b8d810de76697180cbb4add311a23ccda1c5c5597977c
    pin "$root/technical-binary.sha256" 0315fdad59cc3c8546440bc6adf433e748f932ae0473ae47fcd9b23220d07fca
    pin "$root/transformed.sha256" 40f4a49e98da17f8ab9f3a9989fef6628dde3f08dc16f7b40bab04b6c3909387
    pin "$root/inputs.sha256" f0b5debc24eab061911267334f37833d2ee642d69d5466578ea3d45cc049b00f
    pin /root/fdec311-worker-recheck-20261206/fixtures.sha256 bb32fb9e3f3d06e54a0667132e6125ecd42a62f131e44b3db2c4e21190754e90
}
test ! -e "$work" && test ! -L "$work"
mkdir -m 700 "$work"
cd "$root/source"
pin_sources "$1"
sha256sum --check "$root/transformed.sha256"
sha256sum --check "$root/inputs.sha256"
sha256sum --check "$root/technical-binary.sha256"
sha256sum --check /root/fdec311-worker-recheck-20261206/fixtures.sha256
export FDEC_TEST_GGUF=/root/fdec-linux-build-20261204/random-qwen.gguf
export FDEC_TEST_LORA_833=/root/fdec283-adapter-20261206/technical-adapters-v2/adapter-833.gguf
export FDEC_TEST_LORA_1234=/root/fdec283-adapter-20261206/technical-adapters-v2/adapter-1234.gguf
export FDEC_TEST_Q8_1024=/root/fdec292-bound-roles-20261206/technical-encoder-1024.gguf
export FDEC_TEST_LORA_833_1024=/root/fdec292-bound-roles-20261206/technical-adapter-833-1024.gguf
export FDEC_TEST_LORA_1234_1024=/root/fdec292-bound-roles-20261206/technical-adapter-1234-1024.gguf
export TMPDIR="$root/tmp"
prefix='models::selected::tests::shared_binding_tests::quantized_native_tests::worker_tests::'
tests=(
    shared_worker_adaptive_retries_and_restores_across_profiles
    shared_worker_adaptive_retries_only_native_context_once
    shared_worker_adaptive_rejects_status_change_and_failed_restore
    shared_worker_adaptive_cancellation_retains_resources_during_reopen
    shared_worker_adaptive_deadline_retains_resources_during_reopen
    shared_worker_adaptive_rejects_clock_and_floor_rollback
    shared_worker_adaptive_cancel_after_native_open_releases_everything
    shared_worker_adaptive_reopen_failure_closes_worker
    shared_worker_adaptive_rejects_unbounded_or_nonincreasing_context
)
for name in "${tests[@]}"; do
    log="$work/$name.log"
    "$binary" --exact "$prefix$name" --ignored --test-threads=1 > "$log" 2>&1
    python3 -I -B "$parser" "$name" "$log"
done
pin_sources "$1"
sha256sum --check "$root/transformed.sha256"
sha256sum --check "$root/inputs.sha256"
sha256sum --check "$root/technical-binary.sha256"
sha256sum --check /root/fdec311-worker-recheck-20261206/fixtures.sha256
python3 -I -B - "$work/summary.json" <<'PY'
import json, os, sys
data = {'schema':'fdec313-random-adaptive-boundaries/v1', 'phase':'complete', 'tests':9, 'passed':9}
fd = os.open(sys.argv[1], os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
with os.fdopen(fd, 'w', encoding='ascii') as file:
    json.dump(data, file, sort_keys=True, separators=(',', ':'))
    file.flush()
    os.fsync(file.fileno())
PY
printf 'Random adaptive worker boundary controls passed.\n'
