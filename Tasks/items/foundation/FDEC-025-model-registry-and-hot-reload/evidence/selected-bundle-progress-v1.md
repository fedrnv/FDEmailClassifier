# Atomic selected-bundle registry checkpoint

Candidate based on published claim `4f0a540839d7ed0771823af201cd407795a89771`.
The registry can prepare three GGUF snapshots, two prompt descriptors, two
F32 security heads and two calibration files under one shared byte budget.
Each file is read by content-addressed name and checked against its expected
digest. Prompt formats and canonical hashes, head layouts and calibration-to-
head digests are validated before a candidate can be selected. A complete
candidate is switched or rolled back under one revision, and held views retain
the previous immutable bytes. Cross-registry candidates, stale revisions,
validation rejection, missing files, altered content and budget exhaustion
cannot change the active selection.

Windows x86-64, Rust 1.98.0, policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`:

- Initial `cargo test --locked -p fdemailclassifier-core models` FAILED in two
  tests because parallel test cache directories collided on Windows timestamp
  resolution, including one existing registry test. Both test fixtures were
  corrected with per-process atomic sequence numbers; the unchanged test
  command then PASSed, 15 tests. The failure and correction are retained here;
  this is not formal task closure evidence.
- After adding direct missing-file and callback-rejection scenarios,
  `cargo test --locked -p fdemailclassifier-core models::selected`: PASS,
  three focused tests. Concurrent candidates also exercise revision fencing;
  failures preserve held and active snapshots. All fixtures are synthetic,
  and their test-owned temporary files are removed by their fixtures.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`,
  `cargo fmt --all -- --check` and `git diff --check`: PASS. Existing reusable
  build cache remains local. No CUDA check, real mail or trained weights used.

Git blobs in order: `crates/core/src/models/mod.rs`
`26ea88aedcb94c016c76052ef51a67b82da5c717`, `tests.rs`
`cc387c1e5a2cf392c2cfe60240e8e8130e514b5b`, `selected.rs`
`fd7f5d5b08fe7a6d46a4e7a6bc035009e157a74b`, `selected/tests.rs`
`6ca4ca5a5074746a0d69e58413d2044f8b3fe71c`, and models `README.md`
`3051b9dba6bec8f04a18b73313761454140af180`.

The caller supplies expected hashes; the registry does not authenticate their
source, inspect GGUF semantics or verify a producer's selected-package identity.
It does not issue the selected runtime's admission bundle and does not establish
model rights, numerical parity, real-mail authorization or release readiness.
Its snapshot budget excludes native contexts and sealed files. The selected
runtime, FDFiles integration, D003/D004 acceptance and release gates remain open.
