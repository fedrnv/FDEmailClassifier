# Selected-session advisory output checkpoint

Candidate based on claim `e7f8d8e6f15a68dbe54841779b42aa57218a54c5`. A
selected request can now return the existing schema-valid advisory v1
classification directly, retaining the existing intermediate-result API.
The request's cancellation and deadline are checked before and after bounded
composition; incomplete components do not produce a classification. The
function does not perform suggested mailbox actions.

Windows x86-64, Rust 1.98.0, policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`:

- `cargo test --locked -p fdemailclassifier-core runtime`: PASS, 14 tests.
  Synthetic tests drive two concurrent selected requests through v1 JSON
  round trips, preserve their distinct route and security results, reject
  incomplete output and cancellation, and check deadlines and unsupported
  security as unknown. After adding direct compatibility coverage for the
  prior intermediate-result API, `cargo test --locked -p
  fdemailclassifier-core runtime::selected`: PASS, five selected tests.
- `cargo clippy --locked -p fdemailclassifier-core --all-targets -- -D warnings`,
  `cargo fmt --all -- --check` and `git diff --check`: PASS. Existing reusable
  build outputs remain local. No CUDA check, real mail or trained weights used.

Git blobs in order: `crates/core/src/runtime/selected.rs`
`b937667a0d2456139f3cb58e644f601b679fa330`, `selected/tests.rs`
`aed5a018650a9135409d48080977f6ee757f33fd`, and runtime `README.md`
`e06ed6f08dd76132747e9d06c14def57acab4172`.

The selected runtime still has no public admitted-bundle constructor. Model
provenance and current authority, actual numerical parity, exact fallback,
FDFiles connection, D003/D004 acceptance and release are not established by
these synthetic checks.
