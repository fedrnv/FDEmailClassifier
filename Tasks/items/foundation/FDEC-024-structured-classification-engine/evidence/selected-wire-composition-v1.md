# Selected advisory wire composition checkpoint

Candidate based on claim `e11ac0a2c889a7fb8be9b019c67d9c6e299d903e`. The
classifier can compose already-selected general fields and specialist decisions
into the existing version-1 advisory schema. General-provider security labels
are not reused. Clear and flagged specialist decisions retain their labels;
missing or abstained decisions remain unknown, and malware remains unknown.
Missing, empty or duplicate general topics cannot yield a classified result.
The result is data only and cannot execute the suggested action.

Windows x86-64, Rust 1.98.0, policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`:

- `cargo test --locked -p fdemailclassifier-core classifier`: PASS, 17 tests.
  Synthetic tests compare exact v1 wire fields and JSON round trips, preserve
  both provider routing and all four abstention reasons, and reject absent or
  malformed general fields. The tests do not exercise an admitted model.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`,
  `cargo fmt --all -- --check` and `git diff --check`: PASS. Existing reusable
  build outputs remain local. No CUDA check, real mail or trained weights used.

Git blobs in order: `crates/core/src/classifier/mod.rs`
`da5dc1bda7e53fe366c60a393a42857a91843be4`, `tests.rs`
`dbabf59e9e3fdb219267b883b47e162534d5a226`, and classifier `README.md`
`d62b40c028b72149dbf7fb38b7a3f83d18035c16`.

Callers must still bind all values to the same admitted classifier and request.
The function is not yet connected to the selected runtime, public API or
FDFiles. Model authority, real-model numerical parity, exact fallback behavior,
D003/D004 acceptance and release remain unresolved.
