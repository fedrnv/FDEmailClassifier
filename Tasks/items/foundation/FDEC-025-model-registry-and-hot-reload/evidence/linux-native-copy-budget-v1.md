# FDEC-025 Linux native-copy budget

Published execution base `74852549cb31538a0411310b95e800a97e8a48df`; developer policy SHA-256 `b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`. The owner-authorized isolated Linux VPS and Windows workstation used Rust 1.98.0. Only synthetic files and the existing random-weight technical GGUF were used.

The Linux sealed copy reserves its byte length against the originating registry before `memfd_create`. The file and reservation share a library lease which the native model retains until after `fdec_model_close`. Selected-bundle staging constructs all three sealed files as one failure-safe operation. FDEC-253's accepted specification excluded sealed copies; this is a later FDEC-025 change, not a revision of that record.

## Verification

- Linux: `cargo test --locked -p fdemailclassifier-core models --lib`: PASS, 32 passed and 3 ignored for private original inputs. Synthetic tests cover repeated-copy exhaustion, retained trait-object lease, second- and third-file failure with complete budget recovery, intact selection, and independent staged-file lifetimes.
- Windows: the same command passed 30 tests, with the same 3 private-input ignores. The last subsequent code edits restored public documentation and changed one Linux-only test; neither altered Windows behavior.
- Linux: `cargo test --locked -p fdemailclassifier-core --features llama-cpp synthetic_cache_candidate_loads_before_atomic_activation -- --ignored`: PASS on the final candidate. The selected technical fixture loads through the sealed descriptor and keeps its reservation after the intermediate wrapper and admission token are dropped; the final native model releases it. Invalid technical input preserves the prior selection. Fixture SHA-256 `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`; clean pinned llama.cpp revision `29b52d398b294509746ec0a3f28948a3107c0213`.
- Windows: `cargo test --locked -p fdemailclassifier-core --features llama-cpp windows_exclusive_snapshot_loads_native_and_retains_budget -- --ignored`: PASS using the same technical fixture and upstream revision.
- On both operating systems `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings` and the corresponding command with `--features llama-cpp` passed. Windows `cargo test --locked -p fdemailclassifier-core --doc` passed five doctests, including the public admission-constructor compile-fail boundary. `cargo fmt --all -- --check` and `git diff --check` passed.
- An independent agent reviewed the diff read-only, identified the misplaced public doc comment, stale Linux-budget documentation and a potential file-descriptor-reuse test race. All three were corrected and the agent rechecked the diff without further blocking findings. It did not run tests or assess model rights.

Canonical LF source SHA-256:

- `crates/core/src/inference/mod.rs`: `5ee416b098da33b86fded6e81f71abfcab345dbdf53c7bcacd3c7d4290329bcd`
- `crates/core/src/inference/native.rs`: `d132fb208d329e5d46d8002813f8e4c20c64bc0b3b457729a6da77f9e6270f0e`
- `crates/core/src/models/sealed.rs`: `1221548d2ffc112a151a4cc6980145e78b665efc37aefa900968ae18795b67e9`
- `crates/core/src/models/selected.rs`: `955787d4e05efe48a7b1da9da8438c55645f1951ad2707dd8b9cb7cb1a7cdf2f`
- `crates/core/src/models/tests.rs`: `a839631dfc61ab633eacecba0848d9f12eb52a213295aa27377756158a5e84b5`
- `crates/core/src/models/selected/tests.rs`: `e2c34bbb58e41cfe683f42547aa65de447f45f7b9d5b67bc361dc9061266ea50`
- `crates/core/src/models/README.md`: `ffc793b13645f7930784ed3a3b84f651e6e56a77256e04e3d08661cc89860174`
- `docs/models/local-registry-v1.md`: `e6284fe605bb3328e2d710c89d94a179ebbabd2ba2f481f96975f3ba0cfc90c2`

## Boundaries

The counter covers library-managed copy bytes, not total RSS, page/kernel overhead, native contexts or independently duplicated descriptors. Successful integrity or staging does not grant model use, authenticate rights, validate real-model quality or authorize mailbox actions. No trained weight, real mail, CUDA, deployment or release was used. Synthetic test fixtures remove their own temporary files; the isolated VPS source/toolchain and build cache are retained for subsequent authorized verification. Previously policy-rejected cleanup targets were not touched. D003, real admission and FDFiles activation remain open.
