#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail

if [[ $# != 3 ]]; then
    echo 'Usage: bash benchmarks/run-cpu-profile.sh TEST_BINARY TECHNICAL_GGUF NEW_RESULT' >&2
    exit 2
fi

if ! output=$(FDEC_TEST_GGUF="$2" "$1" \
    runtime::tests::fdec044_native_cpu_profile --exact --ignored --nocapture --test-threads=1); then
    printf '%s\n' "$output" >&2
    exit 1
fi

# An exact filter can still exit zero when it selects zero tests.
mapfile -t records < <(printf '%s\n' "$output" |
    sed -n 's/^.*FDEC_CPU_PROFILE \({.*}\)$/\1/p')
if [[ ${#records[@]} != 1 ]]; then
    echo 'Expected exactly one completed native CPU profile' >&2
    exit 1
fi

# Stage beside the destination so a no-clobber hard link publishes the
# complete result atomically, even when two invocations race.
staged=$(mktemp -- "$(dirname -- "$3")/.fdec-cpu-profile.XXXXXXXX")
trap 'rm -- "$staged"' EXIT
printf '%s\n' "${records[0]}" > "$staged"
ln -T -- "$staged" "$3"
