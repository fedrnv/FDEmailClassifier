# FDEC-025 registry implementation checkpoint

Candidate base: `2ab7ebb7152da8c9b6a7e983f945abeaa20b6e53`. Local Windows
and Linux test inputs had matching SHA-256 identities:

| File | SHA-256 |
| --- | --- |
| `Cargo.lock` | `646697c1d7922bb9ad6ef0d889918b0931d45c9cad1fde9a25423b893d25564b` |
| `crates/core/Cargo.toml` | `f3c12fed6288aae0701cfb3dc93acee4472c7413847525623e57b6cb1fe1dbc8` |
| `crates/core/src/lib.rs` | `503659328bb0ad6f8eea80d0a01ab7eea7ac985a96cba27bfc1e6e93540c45aa` |
| `crates/core/src/models/mod.rs` | `084ac965a5cbb22fbd360c63db4db9ca6ed19080e81b072604049a0ab99d8488` |
| `crates/core/src/models/sealed.rs` | `b6b69e96762f6ad9d7d7710cafebc52be01f25b23d45d23ed5e0ac97e8ea5cea` |
| `crates/core/src/models/tests.rs` | `3655c698a01c647b2fcf7ea20bbb2681c23b5bb1513254813f8b584826dcaf63` |

The cache uses externally supplied SHA-256 identities, bounded immutable
snapshots, a validation callback, revision-checked atomic selection and
rollback, and retained views. Linux creates a separately sealed anonymous file
for a native consumer. Windows and Linux reject final symbolic links; Linux
also rejects a FIFO without waiting. The selection is process-local and the
configured size limit applies per snapshot, not to total process memory.

Verification on Windows x86-64, Rust 1.98.0 and MSVC 19.44.35230:

- `cargo test --locked -p fdemailclassifier-core --features llama-cpp`: PASS,
  17 unit tests and 2 documentation tests; one technical-model test is ignored
  here and was run separately on the same backend.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets --features llama-cpp -- -D warnings`,
  `cargo check --locked --workspace`, `cargo fmt --all -- --check`, and
  `git diff --check`: PASS.

Verification on the owner-authorized Ubuntu 26.04.1 x86-64 VPS with Rust
1.98.0 and GCC 15.2, with local pinned llama.cpp and the random-weight technical
fixture set by environment:

- `cargo test --locked -p fdemailclassifier-core --features llama-cpp models`:
  PASS, 9 tests; the model-dependent test is run explicitly below.
- `cargo test --locked -p fdemailclassifier-core --features llama-cpp synthetic_cache_candidate_loads_before_atomic_activation -- --ignored`:
  PASS. The verified synthetic candidate was sealed and loaded on CPU before
  the switch; a later corrupted candidate failed native loading without
  replacing the active snapshot, and the original model continued generating.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets --features llama-cpp -- -D warnings`
  and `cargo check --locked --workspace`: PASS.

The synthetic GGUF SHA-256 is
`734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`;
llama.cpp revision is `29b52d398b294509746ec0a3f28948a3107c0213`. The test
constructs the opaque admission token inside test-only code, not a public
runtime bypass. The real registry still does not issue such tokens; rights,
consent and model compatibility must be established separately.

The new direct dependency is `sha2` 0.10.9 (MIT OR Apache-2.0), with its
resolved transitive versions recorded in `Cargo.lock`. Local Cargo metadata
reports MIT or MIT/Apache licensing for the added dependency graph. This is
not a completed release-distribution license audit. No trained weights, email
bodies, keys, credentials or private consent data were used or committed.

The owner identified FDFiles D084 tasks FDS-844 (sorting integration) and
FDS-845 (category display) as the later integration targets and directed the
removal of the started Distil integration. That work remains separate; no
FDFiles file was changed by this task.
