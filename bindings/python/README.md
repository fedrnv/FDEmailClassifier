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
`synthetic-fixtures` feature builds a test-only wheel exposing a hard-coded
self-test; omit it from normal builds. A synthetic pass does not qualify a model.
No wheel, dependencies, model or dataset is approved for redistribution by this
scaffold. Do not log prepared email or raw result inputs.
