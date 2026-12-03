# FDEC-032 individual request cancellation progress

Published source baseline `6fbf8c0815aa123ad0d72a9f3933283189f48932`; developer policy 5.7 SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
The reviewed candidate adds a typed `Classifier.submit` / `ClassificationRequest`
API backed by the selected runtime cancellation handle. Source identities are
canonical LF SHA-256:

- `bindings/python/src/lib.rs`: `374ac77db118cfcfd085f617f45ddb8dc7a30e70be5c178a16fdd1a2534ea83e`
- `bindings/python/python/fdemailclassifier/__init__.py`: `473d9454e69740b8ac0f02b2d2d22674e01c629833ce09ea66f036ec232ecd3d`
- `bindings/python/python/fdemailclassifier/_native.pyi`: `a7ac4b0400401f63ebb47843caf9ef445ae50d6b7b21e62bc6398b0cff050e41`
- `bindings/python/tests/test_binding.py`: `a0094a99570b8d7a609558141283f512864fc791020ed69029cdf53223625064`
- `bindings/python/README.md`: `87f2769278391006f96228b6b0642474e1997e15899a64e953e97efb1820e882`
- `bindings/python/.gitignore`: `306fd52e74fca6746e12acc750f232de15e71da917756a1270d74c91f5eb7368`

Windows x86-64, CPython 3.13, Rust 1.98.0, PyO3 0.23.5, maturin 1.10.2:

- Locally built `maturin build --locked --manifest-path bindings/python/Cargo.toml
  --target-dir target/python` wheels for CPython 3.13, with and without
  `--features synthetic-fixtures`. Installed each using pip `--no-deps
  --force-reinstall` in the existing task build environment and ran
  `python -m unittest discover -s bindings/python/tests -v`. Normal: PASS,
  eight cases and one intentionally skipped synthetic-only case. Feature-gated:
  PASS, all nine cases. The native synthetic request exercises Python GIL release,
  a second unaffected request, cross-thread cancellation, cancel-before-wait and
  single-consumer error behavior. The normal wheel has no synthetic request or
  self-test. A wrapper-only fixture covers option forwarding and closed-session
  behavior. The normal wheel was reinstalled afterwards and its absence of the
  synthetic request was confirmed.
- `cargo test --locked --manifest-path bindings/python/Cargo.toml --target-dir
  target/python --all-features session_tests`: PASS, three lifecycle tests.
- `cargo clippy --locked --manifest-path bindings/python/Cargo.toml --target-dir
  target/python --all-targets --all-features -- -D warnings`, strict mypy for
  `bindings/python/python`, binding `cargo fmt --check` and `git diff --check`:
  PASS. Both wheels contain `py.typed`, `_native.pyi` and one native extension.
  Normal wheel SHA-256 `d50208b41e328ceb006b8979b4bd106bd71d146d31c64bcff564c7ea57f5efaf`;
  synthetic wheel SHA-256 `77276bebe5d0728118739dc005eab1901943e265622ef0bb4add9cab6b392217`.
- Core FDEC-026 selected-runtime tests at published `c94599b` cover real Rust
  request handles against synthetic providers. This Python test uses a separate
  native synthetic wait callback; it does not demonstrate an end-to-end Python
  session using an admitted selected model. Such admission is not available.

Each request owns a one-consumer waiter and a separate idempotent cancellation
signal. Waiting releases the GIL and the internal mutex. No messages, actual
weights, model admission, mailbox action or CUDA were used. Session-wide close
and the synchronous method remain available. No wheel is approved for
redistribution. The standalone Cargo check inadvertently created
`bindings/python/target` (204254711 bytes measured); an attempt to remove that
specific generated directory was rejected by automatic policy, reason
`blocked by policy`, so it remains on disk. A scoped `.gitignore` prevents
accidental inclusion of Rust build products in commits and does not remove it.
Previously rejected cleanup paths were not touched.

FDEC-032 remains Blocked by actual-model authority and the accepted release and
integration gates, not by the synthetic API implementation. Next in a fresh
task-scoped turn: refresh FDFiles and FDEmailClassifier; assess whether the
owner-requested FDS-844/845 successor work admits further non-activating
synthetic integration, while preserving all current model and real-mail gates.
If not, identify the next independently authorized product task. Existing local
build caches and private model evidence remain available; no real mail,
trained-model execution, deployment or release is authorized by this checkpoint.
