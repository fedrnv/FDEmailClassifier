# Python authenticated status observation

Published execution base `d1fb890716e036065f7a4193a52d784ff8505b85`;
developer policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
Windows local CPython 3.13, Rust/Cargo 1.98 and maturin 1.10.2. Native 5.6
execute admission passed with the accompanying accepted readiness.

The normal Python wheel exposes the core's authenticated status observer. It
requires an explicit issuer key and installation, accepts only immutable bytes
for signed documents, returns one locked `(revision, digest, revoked)` snapshot,
and rejects malformed, unauthenticated, rollback and conflicting observations.
Exceptions contain static messages. The issuer and signed documents in tests
are synthetic: signatures were independently generated with OpenSSL 3.2.1 using
the public RFC 8032 test key and the documented status domain; no real key or
data was used. The observer remains an in-memory preliminary mechanism only.

## Verification

- `cargo test --locked --manifest-path bindings/python/Cargo.toml --target-dir
  target/python`: PASS, three session tests; zero doc tests.
- `cargo clippy --locked --manifest-path bindings/python/Cargo.toml --target-dir
  target/python --all-targets -- -D warnings`, `cargo fmt --manifest-path
  bindings/python/Cargo.toml -- --check`, and `git diff --check`: PASS.
- Built the locked normal wheel with maturin and installed it in the existing
  isolated Python environment. `python -m unittest discover -s
  bindings/python/tests -v`: PASS, 12 tests passed and three test-only fixture
  tests skipped. Coverage includes independently signed statuses, revocation,
  wrong keys/installations/signatures, bounded input, no error data echo,
  rollback, sticky conflict, recovery and consistent Python snapshots. The
  ordinary unadmitted classifier startup remains unavailable.
- A separate agent reviewed the diff and identified missing failure collection
  in the concurrent test. The tests were corrected, a same-revision conflict
  test was added, and the agent rechecked both. The tests exercise different
  Python call orderings under the GIL; they do not prove free-threaded or
  multi-process synchronization.

Git blob identities: `bindings/python/src/lib.rs`
`b99557d12f6016e25ade8f129067610aef858ebb`; `tests/test_status.py`
`eb0a521cef0ef0521da00aabea27e4704f317a2f`; `python/fdemailclassifier/__init__.py`
`d54c0a5d6d52f0064ade911954f75fe488d25b28`; `python/fdemailclassifier/_native.pyi`
`7b4488d5bf29f01e9488c1faa3c5b906a31d60fd`; `bindings/python/README.md`
`6a3e2923c000ebb63950c3c1be31640b375cc7df`. The local wheel SHA-256 is
`62f5ae2635c4cf21ceb260239836da6ef3b037916864eb727f59e9612931ddd8`; it is a
development artifact, not an authorized release or distribution.

This interface does not establish a trusted current pointer, persistent
anti-rollback, a reliable clock, issuer authority, rights, model admission or
an atomic FDFiles publication fence. A future or expired signed status remains
observable and cannot be treated as permission. No trained weights, actual
mail, CUDA, live activation or release was exercised. The original task,
real-model qualification and FDS-2006/2008 remain open. Previously rejected
cleanup targets were not touched.
