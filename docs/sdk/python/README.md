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
cancellation handle is not yet exposed; callers must not assume an in-flight
call stops when a Python thread is abandoned.

The `synthetic-fixtures` Cargo feature is only for local tests and its self-test
accepts no external text. Standard wheels do not expose it. Do not distribute
wheels or model/data artifacts until their separate license and release checks
are complete.
