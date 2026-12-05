# Python SDK development interface

The local wheel exposes typed version-1 classification metadata, strict result
validation, and bounded preparation of decoded fields or MIME. No network or
mailbox action is performed. Treat prepared text as private; never log it.

`Classifier()` without a bundle raises `ModelUnavailableError`. A trusted host
can instead call `Classifier.from_host_bundle(bundle, signed)`, or call
`bundle.start_host_controlled(signed)` for the native session intended for the
FDFiles coordinator, which has not yet been wired to this constructor.
The host-controlled operation consumes the bundle and opens the selected CPU
worker. The host must independently establish the model's rights and trust
inputs as described below; the operation itself does not establish them.
`classify` is synchronous, returns advisory v1
metadata and releases Python's GIL while waiting. The underlying bounded runtime
sets its own timeout, surfaced as `TimeoutError`; cancellation and capacity
failures use distinct `CancelledError` and `BusyError` exceptions. A submitted
request has its own cancellation handle. Calling `close()` signals cancellation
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

`start_host_controlled` checks the supplied signed inputs against the same
retained bundle and consumes it once. A live bundle observation causes
`BusyError` and leaves the bundle available for retry after that observation is
released. Malformed input or invalid limits are rejected before consumption;
signature and status checks happen after ownership transfer, so a failed
check or native startup consumes the bundle. Optional
keyword settings are `context_tokens` (default 2048), `threads` (2),
`queue_capacity` (1), `request_timeout_seconds` (30) and
`startup_timeout_seconds` (default 60, allowed 1 through 300). A timeout does
not interrupt an active native load; its resources and quota remain held until
the worker exits. The optional
`native-cpu` build feature is required for actual CPU model loading.

The calling host must independently configure and protect the issuer, exact
model, status digest, revision floor, clock and Windows staging directory;
establish the rights and eligible mailboxes; and recheck current authority at
each use and publication boundary. A caller can supply a self-signed grant;
passing this check does not itself establish trust, rights or externally current
status. Startup can take time and its supplied timestamp does not become fresh
automatically. The registry budget does not cover all process resources.
Inherited objects reject use after fork; a live multi-threaded runtime has not
been qualified for fork. Actual-model rights, current authority and runtime
qualification remain separate from this software interface.
