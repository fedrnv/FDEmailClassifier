# FDEC-323 Linux x86_64 Rust SDK assembly verification

Published assembly source 9cda156b0b03e0c9aacdd8a89c76a0088dcc6a08 and tree 7fa029a1bcc993487fb77e50303f7ef6e0f1a907. The package script
SHA-256 is 89ddde7c01cbec4b6d5a364cc6c3752834a2e85ac3ed862174f05cb5b0022c83.
Manual FDTasks 5.13 policy SHA-256 is
195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a.

## AC-01. Archive and integrity

From a Linux Git checkout:

```sh
bash scripts/package/rust-sdk.sh 9cda156b0b03e0c9aacdd8a89c76a0088dcc6a08 /root/.fdec323-owned.PnhlLog6/published/fdemailclassifier-rust-sdk-linux-x86_64-source.tar.gz
```

The retained artifact is 287268 bytes with SHA-256 5c4a8f2145d94d7719f01988514fc337931a3b3e09de8b6ee5cfde24a741cba3.
An adjacent `.sha256` file provides the whole-archive checksum.
Two independent assemblies at the published revision matched byte for byte.
`tar -tzf`, manifest cardinality and `sha256sum --strict -c SHA256SUMS`
passed after fresh extraction. The manifest covers 154 payload files.
The script rejected malformed and missing Git revisions and an occupied
output. The prior artifact digest remained identical. Altering the extracted
NOTICE caused checksum verification to fail.

The inspected contents comprised the locked workspace manifests, build inputs,
Rust SDK and sample, referenced schemas and synthetic fixtures, published
license and attribution materials, and generated package metadata. Only the
specific prompt and synthetic calibration vector files are included from
training paths. The artifact has no Git metadata, task policy, credentials,
private training material, private email data, model weights, or compiled libraries.
The Cargo metadata retains the repository's version and publication settings.
The assembly command only reads tracked Git blobs, emits and hashes package
files, and archives them locally.

## AC-02. Extracted consumer and native CPU runtime

The acceptance run used a fresh SDK extraction from the published claim
4024ba8a30a44afd4e240b87d64479c2851c824d and an empty build target directory.
The assembly script was byte-identical to the subsequent source commit.
Every build input in the handoff archive matched that extraction. Comparing
the manifests and BUILD-INPUTS.txt proved that only the generated source commit
field changed when assembling against the published implementation commit.

```sh
cargo run --locked --offline --target x86_64-unknown-linux-gnu -p fdemailclassifier-example --features fdemailclassifier-core/llama-cpp
cargo test --locked --offline --target x86_64-unknown-linux-gnu -p fdemailclassifier-core --features llama-cpp --lib runtime::tests::owned_cpu_session_runs_synthetic_message_with_technical_model -- --ignored --exact --test-threads=1
```

Both commands exited zero. The public sample built with the CPU backend feature and
ran its typed-input and local configuration example. The exact runtime test
loaded the random-weight technical GGUF, used the CPU device and completed
a request that produced a serializable advisory result. Exactly one
selected test passed. The archive assembly invokes no product tests. The Rust build emitted existing dead-code warnings in the optional model binding modules.

Environment was Ubuntu 24.04.5 LTS on the local WSL2 x86_64 host, Rust and
Cargo 1.98.0, GNU C++ 13.3.0, CMake 3.28.3, Git 2.43.0, GNU tar 1.35 and
gzip 1.12. Cargo used the pre-existing offline source cache with lockfile
SHA-256 35814ad16079376c5710498df68a454f24394f2418d4dec076dec9f2a12b7f32.
The clean Git build source was ggml-org/llama.cpp revision
29b52d398b294509746ec0a3f28948a3107c0213. Its LICENSE SHA-256 was
94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d.
The isolated technical GGUF SHA-256 was
88fe1b7d26a3938d624bcdc3ef652541b1559ce75741a64f53c24ea0a92ec604.
Backend source and Cargo packages are separate build inputs. The fixture
exercises the native code technically under the existing test-only boundary.

## Validation and cleanup

The staged source passed `git diff --cached --check` and the production
`powershell -NoProfile -File scripts/validate_tasks/repository.ps1`
check with 203 records. The implementing actor inspected the full diff and
archive contents. D005 integration and independent review remain separate.

Evidence is local in /root/.fdec323-owned.PnhlLog6. The retained
`precommit.log` SHA-256 is 29e7c3020a80eafc2c0dd3ea3d9b0b46a35e3dfb591fc48cf89bd883bb8b6854 and
`published/assembly.log` SHA-256 is 5087a259f242be9f87a1160abfb5d750ae7ecaf2e5f9ace5250c6fd9fa6c3966.
An initial multiline WSL command was stopped after argument serialization
changed its structure. Two NTFS-mounted source setup attempts were stopped
in favor of a committed Git bundle imported to Linux ext4. Neither attempt
reached the consumer build or produced verification evidence. Owned
disposable setup and build paths were removed and the artifact, logs,
recorded verification commands, reusable shared toolchain, native checkout,
Cargo sources and synthetic fixture were retained. The package artifact remained local.
