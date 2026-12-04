# Python request through the selected synthetic worker

At execution base `347ac4e070131f7f4aefbdf8ea2b3388f6fb75ed`, the existing
Python `synthetic-fixtures` feature now enables the core's fixed-input selected
worker fixture. Its new private test function returns the same `NativeRequest`
used by the binding and a read-only start signal. It accepts a blocking mode,
not caller message text or model paths; the ordinary wheel has no such function.
This exercises Python result serialization and cancellation across the actual
selected Rust worker, with synthetic providers and a fixed synthetic message.
It is not an admitted-model session or a classifier for arbitrary inputs.

Windows x86-64, CPython 3.13, Rust 1.98.0, PyO3 0.23.5 and maturin 1.10.2:

- `cargo test --locked --manifest-path bindings/python/Cargo.toml --target-dir
  target/python --features synthetic-fixtures session_tests`: PASS, three tests.
- `cargo clippy --locked --manifest-path bindings/python/Cargo.toml --target-dir
  target/python --all-targets --features synthetic-fixtures -- -D warnings`,
  binding `cargo fmt -- --check` and `git diff --check`: PASS.
- Built and installed local wheels with `maturin build --locked --manifest-path
  bindings/python/Cargo.toml --target-dir target/python --interpreter <build-venv-python>`;
  the test wheel additionally used `--features synthetic-fixtures`. Installed
  each into the existing task build environment with pip `--no-deps
  --force-reinstall`, then ran `python -m unittest discover -s
  bindings/python/tests -v`. Test wheel with `FDEC_EXPECT_SYNTHETIC=1`: PASS,
  10 tests. Normal wheel without that variable: PASS, eight tests, two
  synthetic-only tests skipped. The normal wheel was left installed.
- The new Python test checks route fields and specialist decisions, rejects an
  extra message argument, checks single-consumer behavior, waits for synthetic
  generation to start, cancels from another thread and observes CancelledError.
  Bounded retries handle permit release after the prior fixture's shutdown.
  The normal-wheel test verifies both the function and signal class are absent.

Wheel SHA-256: synthetic
`18708f53981c721b026fba2915e6aff9f507c3fc775fb879650b16d231c056eb`;
normal `404597da2a0d107da231fa4e3a20e166ab636e1d2052e33899ab0ae89a14cd6f`.
Reviewed Git blobs: `bindings/python/Cargo.toml`
`b92b3a2b19d9e077625a67778f5f7117e952230b`, `src/lib.rs`
`490b79e3ef2fcb216bdc21b017583599238e1236`, `tests/test_binding.py`
`9144e95b87e497d765bb34aebdb39f8531ec21d6`, `README.md`
`513c4ec7ea60ba33b5811e24e3a6ee1fe922498b`.

The synthetic feature must not be used for real mail or as proof of model
quality. No trained model, actual mail, model admission, CUDA, external deploy
or release was used. Previously denied cleanup targets were not touched.
FDFiles queue/supervisor integration, model-use authority, actual model
qualification and FDEC-032/D005 closure remain open.
