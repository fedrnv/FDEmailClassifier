#!/usr/bin/env bash
# Copyright 2026 FDEmailClassifier contributors
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail

root=$(cd -- "$(dirname -- "$0")/../.." && pwd -P)
cd -- "$root"
sdk_base=d11304da0463c5e800c472a43421b863a2757cf2
[[ $(uname -s -m) == 'Linux x86_64' ]]
[[ $(rustc -vV) == *'host: x86_64-unknown-linux-gnu'* ]]
work=$(mktemp -d)
cleanup() {
    local status=$?
    for target in "$work/old-target" "$work/current-target"; do
        if [[ -d $target ]]; then
            cargo clean --offline --target-dir "$target" || status=1
        fi
    done
    # mktemp gives this invocation sole ownership of the tree.
    rm -rf -- "$work"
    exit "$status"
}
trap cleanup EXIT
mkdir -- "$work/old" "$work/consumers"
git archive "$sdk_base" -- Cargo.toml Cargo.lock rust-toolchain.toml crates     examples/rust docs/sdk/rust schemas include bindings/cpp tests/conformance     training/baseline/prompt.py | tar -xf - -C "$work/old"

build=(build --offline --locked -p fdemailclassifier-ffi --lib --features synthetic-fixtures)
(cd -- "$work/old" && cargo "${build[@]}" --target-dir "$work/old-target")
cargo "${build[@]}" --target-dir "$work/current-target"
cargo run --offline --locked -p fdemailclassifier-ffi --target-dir "$work/current-target"     --features synthetic-fixtures --bin generate-header -- --check

old="$work/old"
old_lib="$work/old-target/debug/libfdemailclassifier_ffi.so"
current_lib="$work/current-target/debug/libfdemailclassifier_ffi.so"
for language in c cpp; do
    if [[ $language == c ]]; then
        compiler="${CC:-cc}"
        standard=c11
    else
        compiler="${CXX:-c++}"
        standard=c++17
    fi
    "$compiler" -std="$standard" -Wall -Wextra -Werror -pedantic         -DFDEC_ENABLE_SYNTHETIC_FIXTURES -I "$old/include" -I "$old/bindings/cpp"         "$old/tests/conformance/probe.$language" -L "$(dirname -- "$old_lib")"         -lfdemailclassifier_ffi -Wl,-rpath,'$ORIGIN' -o "$work/consumers/probe-$language"
done
cp -- "$old_lib" "$work/consumers/"
fixture=('Synthetic subject' 'Synthetic body' '' 0)
(
    cd -- "$work/consumers"
    unset LD_LIBRARY_PATH LD_PRELOAD
    for language in c cpp; do
        for scenario in classify cancel; do
            "./probe-$language" "${fixture[@]}" "$scenario" > "$language-$scenario.before"
        done
    done
    cp -- "$current_lib" .
    for language in c cpp; do
        for scenario in classify cancel; do
            "./probe-$language" "${fixture[@]}" "$scenario" > "$language-$scenario.after"
            cmp -- "$language-$scenario.before" "$language-$scenario.after"
        done
    done
)
printf 'PASS: historical C11 and C++17 binaries work after a Linux x86_64 shared-library upgrade\n'
