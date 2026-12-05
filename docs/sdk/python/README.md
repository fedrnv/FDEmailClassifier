# Python SDK development interface

The local wheel exposes typed version-1 classification metadata, strict result
validation, and bounded preparation of decoded fields or MIME. No network or
mailbox action is performed. Treat prepared text as private; never log it.

`Classifier()` currently raises `ModelUnavailableError`: the selected Rust
runtime requires an admitted bundle, and the core does not yet expose a public
admission constructor. This is intentional and does not qualify an actual model.
Once admission is available, `classify` is synchronous, returns advisory v1
metadata and releases Python's GIL while waiting. The underlying bounded runtime
sets its own timeout, surfaced as `TimeoutError`; cancellation and capacity
failures use distinct `CancelledError` and `BusyError` exceptions. A Python
cancellation handle is not yet exposed. Calling `close()` signals cancellation
of the active request and shuts down the entire session, affecting queued work;
it is idempotent and need not wait for native work to finish. Native decoding
stops cooperatively, so callers must not assume immediate termination. Abandoning
a Python thread alone does not close the session.

The `synthetic-fixtures` Cargo feature is only for local tests and its self-test
accepts no external text. Standard wheels do not expose it. Do not distribute
wheels or model/data artifacts until their separate license and release checks
are complete.

## Preliminary protected bundle

An existing `PreliminaryCandidate` can call `prepare_native(signed)` on Linux,
or `prepare_native(signed, staging_dir=trusted_local_directory)` on Windows.
It returns an opaque `PreliminaryNativeBundle` holding that same candidate,
its quota and protected component snapshots. Only one bundle or preparation
per candidate may be live. `bundle.recheck(signed)` verifies supplied signed
inputs against the retained candidate; its returned observation keeps the
bundle alive. Release all references when they are no longer needed.

The host must independently configure and protect the issuer, status digest,
revision floor, clock and Windows staging directory, and recheck current
authority at each actual use and publication boundary. Preparation can take
time and its supplied timestamp does not become fresh automatically. The
registry budget does not cover all process memory or resources. Neither this
bundle nor its observation admits a model or opens a classifier; actual
rights, trusted current authority and runtime qualification remain separate.
