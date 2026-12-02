# Selected multi-model session checkpoint

Candidate based on published claim `19a126d24650c12c100b9f4b731038ced501c72b`.
The selected route now owns the two general providers and the separate base
security encoder on one CPU worker, with the original field routing and the
two specialist calculations applied to each same-request feature vector. It
returns an intermediate result, not a complete wire classification or mailbox
action. Incomplete provider output, failed extraction/scoring, cancellation and
deadlines do not produce that intermediate result; unqualified security bands
abstain. The existing bounded queue and global budget semantics apply, with
three session and thread reservations held until the worker exits. The
selected bundle has no public constructor; the future admission boundary must
bind every model, descriptor, specialist, calibration, language, authorization
and actual numerical tolerance to the evaluated package.

Windows x86-64, Rust 1.98.0, policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`:

- `cargo test --locked -p fdemailclassifier-core runtime`: PASS, 13 tests,
  including four selected-session tests. Two concurrently outstanding synthetic
  requests returned different expected topics, priority and security decisions;
  recorded component calls used the corresponding input. The tests also cover
  cancellation, full queue, malformed provider output, CPU device mismatch and
  partial resource reservation rollback. No trained model or real mail was used.
- `cargo test --locked -p fdemailclassifier-core --doc runtime::selected`:
  PASS, outside code cannot replace the bundle's base encoder through its
  private field.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets --features
  llama-cpp -- -D warnings`, `cargo fmt --all -- --check` and `git diff --check`:
  PASS. The clean pinned llama.cpp source and Visual Studio CMake were supplied.
  No CUDA testing was performed. Reusable existing build artifacts remain local.

Git blobs in order: `crates/core/src/runtime/mod.rs`
`aa309044d177265a9192a0dfd6f3f80d7eb169fe`, `selected.rs`
`45f69da326e154ced669bc370d2f4b1e9cc52ecc`, `selected/tests.rs`
`9a3d559b6a70edde6d6c5ddb31ee411c62e7c2c5` and runtime `README.md`
`067c300991086203aba9828fdf4c61ba1308a549`.

This is not model admission, actual-model evaluation, FDFiles integration,
production activation or release. The prior native timing variability remains
unresolved; these synthetic checks do not establish throughput or a real-model
numerical tolerance. The original missing authority and D003/D004 gates remain.
