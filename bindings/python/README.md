# Python binding (development)

This isolated PyO3 workspace builds a local typed wheel without HTTP. It exposes
the strict version-1 result contract and the existing bounded email preparation.
`Classifier` uses the selected Rust runtime but currently fails explicitly at
startup because the core has no public admitted-bundle constructor. The binding
never admits a path, downloads a model or grants authority to process mail.
Closing a session signals its active work and affects all queued requests;
`Classifier.submit(...)` returns a `ClassificationRequest`. Its `result()`
waits once and its `cancel()` signals only that request, including from another
thread. A result already returned cannot be retracted; `classify(...)` remains
the synchronous convenience method. Startup still requires an admitted bundle.

Build locally with the pinned maturin version in `pyproject.toml`. The optional
`synthetic-fixtures` feature builds a test-only wheel exposing fixed-input
fixtures, including the selected Rust worker; omit it from normal builds. The
test-only session exercises the regular Python submit path but rejects every
raw input except its fixed synthetic subject and body before normalization; the
worker itself constructs those constants and accepts no caller mail. The test
result has the ordinary result shape and must be kept in isolated synthetic
tests, never used for mailbox decisions. A synthetic pass does not qualify a
model.
No wheel, dependencies, model or dataset is approved for redistribution by this
scaffold. Do not log prepared email or raw result inputs.

For a local CPU-backed build, make CMake and a supported C++ toolchain available,
point `FDEC_LLAMA_CPP_DIR` at the clean, pinned llama.cpp checkout required by
the core build, and enable `native-cpu`:

```powershell
$env:FDEC_LLAMA_CPP_DIR = '<pinned-llama-cpp-checkout>'
maturin build --locked --manifest-path bindings/python/Cargo.toml --features native-cpu
```

The core verifies the checkout and builds the CPU backend with CUDA disabled.
Without `native-cpu`, the extension is a development scaffold without native
inference. Even with it, `Classifier()` remains unavailable until the separate
trusted model-admission bridge exists. Enabling the feature does not approve
weights or license the resulting wheel for distribution.
