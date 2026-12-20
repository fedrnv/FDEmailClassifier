#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
export LC_ALL=C GIT_NO_REPLACE_OBJECTS=1
unset CDPATH TAR_OPTIONS GZIP
umask 022

fail() { printf '%s\n' "$*" >&2; exit 1; }

[[ $# == 2 ]] || fail "Usage: bash scripts/package/rust-sdk.sh COMMIT OUTPUT.tar.gz"
[[ $(uname -s):$(uname -m) == Linux:x86_64 ]] || fail "Use Linux x86_64"
revision=$1
[[ $revision =~ ^[0-9a-f]{40}$ ]] || fail "Use a full Git commit SHA"
output_dir=$(cd -- "$(dirname -- "$2")" && pwd -P)
output=$output_dir/$(basename -- "$2")
[[ ! -e $output && ! -L $output ]] || fail "Output already exists: $output"

repo=$(git -C "$(dirname -- "${BASH_SOURCE[0]}")" rev-parse --show-toplevel)
cd -- "$repo"
[[ $(git cat-file -t "$revision") == commit ]] || fail "Git commit unavailable: $revision"

work=$(mktemp -d -- "$output_dir/.rust-sdk.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
package=fdemailclassifier-rust-sdk
root=$work/$package
mkdir -- "$root"

# Preserve the workspace members and the files referenced at compile time.
paths=(
    Cargo.toml Cargo.lock rust-toolchain.toml LICENSE NOTICE
    crates/core/Cargo.toml crates/core/build.rs crates/core/src
    crates/ffi/Cargo.toml crates/ffi/README.md crates/ffi/src
    crates/server/Cargo.toml crates/server/src
    examples/rust/Cargo.toml examples/rust/src
    docs/sdk/rust/README.md docs/legal/THIRD_PARTY.md
    docs/api/dependency-audit.md docs/api/dependency-audit-bsd-v1.md
    docs/api/dependency-audit-fdec025-v1.md docs/api/dependency-audit-fdec036-v1.md
    docs/api/dependency-audit-fdec328-v1.md docs/api/dependency-inventory.json
    docs/api/dependency-notices docs/legal/cargo-supply-chain-review.md
    schemas/classification-v1.schema.json schemas/rest-api-v1.openapi.json schemas/examples
    training/baseline/prompt.py training/calibration/fixtures/boundaries-v1.json
)
for path in "${paths[@]}"; do
    git cat-file -e "$revision:$path" || fail "Missing SDK input: $path"
done
git ls-tree -rz "$revision" -- "${paths[@]}" > "$work/entries"
while IFS= read -r -d '' entry; do
    path=${entry#*$'\t'}
    # Copy canonical blobs. Symlinks, submodules, model files and arbitrary
    # binary inputs are outside this source package.
    case "$path" in
        Cargo.lock|LICENSE|NOTICE|docs/api/dependency-notices/*/LICENSE*|docs/api/dependency-notices/*/COPYING|*.toml|*.rs|*.md|*.json|*.cpp|*/CMakeLists.txt|training/baseline/prompt.py) ;;
        docs/api/dependency-notices/windows-sys-0.61.2/license-apache-2.0|docs/api/dependency-notices/windows-sys-0.61.2/license-mit) ;;
        *) fail "Unexpected SDK input: $path" ;;
    esac
    case "$entry" in
        '100644 blob '*|'100755 blob '*) ;;
        *) fail "Unsupported SDK input type: $path" ;;
    esac
    mkdir -p -- "$root/$(dirname -- "$path")"
    git cat-file blob "$revision:$path" > "$root/$path"
done < "$work/entries"

toolchain=1.98.0
backend=https://github.com/ggml-org/llama.cpp
backend_revision=29b52d398b294509746ec0a3f28948a3107c0213
backend_license_sha256=94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d
grep -Fxq "channel = \"$toolchain\"" "$root/rust-toolchain.toml" ||
    fail "Update the reviewed Rust toolchain pin"
grep -Fxq "const REVISION: &str = \"$backend_revision\";" "$root/crates/core/build.rs" ||
    fail "Update the reviewed llama.cpp source and license pins"

cat > "$root/BUILD-INPUTS.txt" <<EOF
source_commit=$revision
target=x86_64-unknown-linux-gnu
rust=$toolchain
cargo_lock=Cargo.lock
native_feature=llama-cpp
native_repository=$backend
native_commit=$backend_revision
native_license=MIT
native_license_url=$backend/blob/$backend_revision/LICENSE
native_license_sha256=$backend_license_sha256
EOF

cat > "$root/README.md" <<'EOF'
# FDEmailClassifier Rust SDK source package

This source snapshot targets x86_64 Linux with Rust and Cargo 1.98.0,
Git, CMake and a GNU-compatible C/C++ toolchain. The Cargo manifests and
lockfile retain the repository's development package metadata. See
[the Rust SDK API guide](docs/sdk/rust/README.md) for the public interface.

Extract the archive into an empty directory, enter the package directory
and check `sha256sum --strict -c SHA256SUMS`. Confirm the archive's SHA-256
against the digest supplied with the artifact before extracting it.

Provide the locked Cargo registry dependencies through Cargo or a compatible
offline mirror. For native CPU inference, check out the exact llama.cpp commit
listed in [BUILD-INPUTS.txt](BUILD-INPUTS.txt) in a separate clean Git checkout.
The build checks both the revision and the checkout contents. With the checkout's
absolute path assigned to `FDEC_LLAMA_CPP_DIR`, build the SDK consumer example:

```sh
cargo +1.98.0 build --locked --target x86_64-unknown-linux-gnu \
  -p fdemailclassifier-example --features fdemailclassifier-core/llama-cpp
```

The host provides model admission and runtime resources. The archive contains
project source and license material. Cargo registry packages, native backend
source, models, data and compiled libraries are acquired separately as needed.
See [LICENSE](LICENSE), [NOTICE](NOTICE) and [third-party notices](docs/api/dependency-notices).
The separately acquired backend license is identified in BUILD-INPUTS.txt.

The [initial dependency audit](docs/api/dependency-audit.md) and its
[historical inventory](docs/api/dependency-inventory.json) record the initial
dependency graph. Use [Cargo.lock](Cargo.lock) for the resolutions shipped
with this snapshot. The [REST transport audit](docs/api/dependency-audit-fdec036-v1.md)
and [matchit and Serde audit](docs/api/dependency-audit-fdec328-v1.md)
document specific changes and the retained notice paths. The
[Cargo supply-chain review procedure](docs/legal/cargo-supply-chain-review.md)
requires a full repository checkout, including its review tools and policies.
The prior audits cover their recorded candidates. Redistribution requires
review of the exact artifact and operator approval.

To reproduce a historical receipt, check out its recorded producer commit
and run that checkout's scripts/package/rust-sdk.sh with the same commit
and a fresh output path.
EOF

(
    cd -- "$root"
    find . -type f ! -path './SHA256SUMS' -print0 | sort -z |
        xargs -0 sha256sum > SHA256SUMS
)
tar --format=ustar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner \
    -C "$work" -cf - -- "$package" | gzip -n > "$work/archive.tar.gz"
# The hard link publishes the complete artifact atomically and fails if another
# writer created the output while this invocation was running.
ln -T -- "$work/archive.tar.gz" "$output"
sha256sum -- "$output"
