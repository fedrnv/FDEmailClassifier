# Fixed-input Python submission fixture

Published execution base `3d100004951fa458e049338e940458639bae020f`;
developer policy SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
Windows local CPython 3.13, Rust 1.98 and maturin 1.10.2. Only fixed synthetic
input, fake model components and local test sessions were used.

The feature-gated fixture exposes a private synthetic session factory for the
ordinary Python `Classifier.submit` and `classify` path. Its binding rejects
all raw values other than the two fixed constants and `html=false` before any
normalization or queueing. The core session builds the fixed message itself,
accepts no caller content and does not expose its internal worker. Normal
builds contain no fixture factory. A synthetic result has ordinary v1 result
shape and must be confined to isolated synthetic tests; this is not admitted
model inference or proof of quality.

- `cargo test --locked -p fdemailclassifier-core --features synthetic-fixtures
  runtime::selected::synthetic --lib`: PASS, one test.
- `cargo test --locked --manifest-path bindings/python/Cargo.toml --target-dir
  target/python --features synthetic-fixtures session_tests`: PASS, three tests.
- `cargo clippy --locked --manifest-path bindings/python/Cargo.toml --target-dir
  target/python --all-targets --features synthetic-fixtures -- -D warnings`,
  both workspace formatting checks and `git diff --check`: PASS.
- Built distinct locked normal and synthetic local wheels with maturin, then
  installed and tested each in the existing isolated Python environment. The
  synthetic wheel passed 11 tests; the normal wheel passed eight and skipped
  the three test-only cases. The normal wheel was reinstalled after the test.
  Tests cover fixed-message submit/classify, wrong raw strings, Unicode and
  HTML rejection, bounded queue, cancellation, close, absent factory in normal
  builds and unavailable unadmitted startup.
- Independent agent review identified preprocessing under the session mutex in
  the initial candidate; it was corrected before the final test. Re-review
  confirmed the original admitted-path ordering and the synthetic restriction.

The local normal wheel SHA-256 is
`70ba8c8b13e7c7af3249328308ce79f2025c3ffc5826c8bab8e18903b519b3eb`;
the synthetic wheel SHA-256 is
`feee7b24229338774b1a91d3d8de76246bd5479318e2120191ec27c5e69be91d`.
The two wheels remain in an isolated task-created local cache for the next
synthetic FDFiles integration check; neither is a release artifact.

Canonical Git-blob SHA-256:

- `bindings/python/README.md`: `d6d4a1522ef9fe7f168974647d82936b436d29d57117e0d4e9cecfca6fc10bb8`
- `bindings/python/src/lib.rs`: `a56e329590a1641a19f7c8bec72ae02d4869df037361f177155c7c0180216e35`
- `bindings/python/tests/test_binding.py`: `adda9c83187b9f651b6df8592bc6b0f4edb2dbaa7c528e2373908fd6cd4e57cf`
- `crates/core/src/runtime/selected/synthetic.rs`: `b544677da9062119ddddc3c9db65cb0235be78f80efe4f1267e192e2d65640c1`

No trained model, actual mail, model admission, CUDA, live activation or release
was used. FDS-2006/2008, current authority, actual model qualification and
FDEC-032 closure remain open. Previously rejected cleanup targets were untouched.
