#!/bin/sh
# Copyright 2026 FDEmailClassifier contributors
# SPDX-License-Identifier: Apache-2.0
set -eu

if [ "$#" -ne 1 ] || [ "$1" != "--compile-only" ]; then
    printf 'Usage: sh examples/cpp/verify-linux.sh --compile-only\n' >&2
    exit 2
fi

cd "$(dirname "$0")/../.."
mkdir -p target
build_dir=$(mktemp -d target/fdec-cpp-linux.XXXXXXXX)
trap 'rm -f -- "$build_dir/example.o" "$build_dir/smoke.o"; rmdir -- "$build_dir"' EXIT

"${CXX:-g++}" -std=c++17 -Wall -Wextra -Werror -pedantic -I include -I bindings/cpp \
    -c examples/cpp/example.cpp -o "$build_dir/example.o"
"${CXX:-g++}" -std=c++17 -Wall -Wextra -Werror -pedantic -DFDEC_ENABLE_SYNTHETIC_FIXTURES \
    -I include -I bindings/cpp -c examples/cpp/smoke.cpp -o "$build_dir/smoke.o"
printf 'Linux C++17 example and contract compilation PASS\n'
