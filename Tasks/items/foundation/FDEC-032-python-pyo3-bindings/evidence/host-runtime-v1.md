# Python host-controlled selected CPU worker

Execution baseline: `7060a04`; core host-controlled worker published at
`30e4d89357b9d7c424498e1c84bb928f9bdc612a`. The existing Python protected
bundle now provides `start_host_controlled`; it consumes the exact bundle into
the core CPU worker and returns the existing native classifier type required by
the FDFiles coordinator. `Classifier.from_host_bundle` wraps the same operation.
No FDFiles bootstrap or mailbox worker is connected by this change.

The bundle mutex protects `take`, `Arc::try_unwrap` and restore together. A
live or in-flight observation causes `BusyError` and preserves the bundle;
malformed dictionaries and invalid limits also fail before consumption. After
ownership transfer, failed signature checks and failed native startup consume
the bundle. The worker receives the exact `Arc<HeldCandidate>` as its quota
guard, while startup runs without the Python GIL. Inherited objects reject use
before touching their mutex; the child Drop forgets inherited synchronization.

The caller is the trust boundary: it must independently protect issuer,
current status and rollback, model rights, clock and eligible accounts, and
recheck status at use and publication. The SDK can verify a self-signed grant
chosen by the caller; it does not establish independent rights or freshness.
The host guard must be candidate-specific and is not an admission decision.

## Verification

- Windows x86-64, CPython 3.13, pinned maturin 1.10.2 and CPU-only native build:
  the ordinary, no-synthetic-feature wheel SHA-256
  `1df83a785e32c23531b294e71fab847e34bb35faa5b2bd39192de531880aac20`
  passed `python -B -m unittest discover -s bindings/python/tests -p
  test_host_runtime.py -v` (5 tests). The full preceding suite passed 24 with
  11 explicitly skipped before the final test-only extension; the affected
  focused suite was rerun on the final wheel. The technical 15,676,512-byte
  random GGUF reached the real CPU worker, returned the expected native type,
  rejected an unsafe marker as classification failure, held the quota until
  worker shutdown, and supported the high-level factory. No quality result is
  inferred from random weights.
- The default no-CPU wheel SHA-256
  `75cdd6ebd9fabfea5f0f2f3b4cd5a771889157b6dedfebf72a441a94cd53ca45`
  passed four focused tests with the CPU case skipped. An additional check
  supplied the valid technical GGUF and public signatures and confirmed that
  startup returns `ModelUnavailableError` without the backend. The final
  CPU-feature wheel was reinstalled; it exposes the host method and no
  `_synthetic_request` factory. These wheels are local, not released artifacts.
- On the authorized Linux VPS, a locally built CPython 3.13.5 extension with
  `native-cpu` passed the full 35-test suite with nine skips, including the
  isolated quiescent POSIX fork test. After adding the positive high-level
  scenario and final nonfunctional Rust annotation, the five affected focused
  tests passed again against a rebuilt extension. Initial source archive SHA-256
  `3056ead0b0458fa3f2f5595fc99f3b15cd82282936cce70d1f0713336a056051`;
  the final candidate/test files were copied separately and the changed Rust
  file touched before rebuilding. This was an extension build, not a Linux wheel.
- `cargo test --locked --manifest-path bindings/python/Cargo.toml --target-dir
  target/python` passed three Rust tests. Python-workspace clippy with all
  targets and warnings denied, formatting and `git diff --check` passed.
  An initial compile failed on an invalid root-level `pub(super)` visibility;
  correcting it passed. Initial clippy rejected the PyO3 method's argument
  count; a documented local allowance for the keyword interface passed.
- The native fixture SHA-256 is
  `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`;
  llama.cpp revision `29b52d398b294509746ec0a3f28948a3107c0213`. The suite
  checks live observation versus consume, concurrent starts, recheck/start
  racing, invalid inputs, consumed failures and candidate quota after normal
  close. It does not deterministically hold a real Python quota across a
  startup timeout. Core tests cover a generic host guard across a test barrier;
  the concrete Python timeout path is supported by ownership review, not a
  direct timeout test. A native load may continue after timeout.
- Independent review found no remaining concrete blocking issue and identified
  the explicit timeout limitation and the still-unwired FDFiles bootstrap. It
  did not run tests, assess rights or authorize deployment.

Normalized source SHA-256:

- `bindings/python/src/candidate.rs`: `5fb5222327cc5d7f50da82d39803525aeee1dbf1d7b65e187c31a329a76fbcab`
- `bindings/python/src/lib.rs`: `a19b88f841b32cb569bd5e57b1170249e344401187f9bac0e3752fed416eda67`
- `bindings/python/python/fdemailclassifier/__init__.py`: `cb2229274249218ba92080d2c1c436e105ae23c825be15a4702e3ceeeda9def4`
- `bindings/python/python/fdemailclassifier/_native.pyi`: `cee422ae600907a77f2e01d05f575d80e0834b5cedab06907d63be48d983c1da`
- `bindings/python/tests/test_host_runtime.py`: `7c651d278c50cad52d3f908f951ea6e2ee445c4238cd91327bcff41b960d376f`
- `bindings/python/tests/test_native_bundle.py`: `8a5fcdbb83d8f68513a4d3ed7db8fd07dd666a3572250e07d28e6a620afeb743`
- `bindings/python/README.md`: `022c7b2c742cc33241602bcbeb5bd88e8487b177ab89f29ae80fdac9426d59fa`
- `docs/sdk/python/README.md`: `8d297e6519584141ad162f4f5f1e0b650af4bf244d949a85f4eea170349f4c2c`

This is not actual-model quality, legal rights, real-mail consent, FDFiles
integration or release evidence. No trained weights, private mail, CUDA,
production activation, model distribution or release was used.
