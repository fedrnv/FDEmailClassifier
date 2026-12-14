#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "$0")/.."
revision=${1:-HEAD}
tree=$(git rev-parse --verify --end-of-options "${revision}^{tree}")
git archive --format=tar "$tree" -- \
    Dockerfile Cargo.toml Cargo.lock LICENSE NOTICE \
    crates/core crates/server crates/ffi/Cargo.toml crates/ffi/src/lib.rs \
    examples/rust/Cargo.toml examples/rust/src/main.rs \
    docs/sdk/rust/README.md docs/legal/THIRD_PARTY.md 'docs/api/dependency-audit*.md' \
    docs/api/dependency-notices \
    training/baseline/prompt.py schemas/classification-v1.schema.json \
    schemas/rest-api-v1.openapi.json deploy/healthcheck.sh |
    docker build --platform linux/amd64 --network "${FDEC_BUILD_NETWORK:-default}" \
        --tag "${FDEC_IMAGE:-fdemailclassifier-local:standalone-v1}" -
