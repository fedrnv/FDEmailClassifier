# FDEC-316 retained Python baseline wrapper review

During preparation, an independent reviewer noted that Python `-B` prevents
writing bytecode but does not prevent reading an existing `.pyc`. The earlier
FDEC-315 environment contained bytecode caches, while its source-hash check did
not independently identify the bytes actually executed from such a cache.
FDEC-316 uses a unique empty `-X pycache_prefix` and checks it before and after
each case; it does not delete or alter the earlier environments.

A separate read-only reviewer examined the currently retained default and
private FDEC-315 wrappers and bytecode without executing the bytecode or model.
On the same CPython 3.13.5, the current timestamp-based headers matched their
current source metadata and interpreter magic. Recursively compared code
objects matched a fresh compilation of each inspected source, including
bytecode, constants, nested code, names, arguments, flags, line and exception
tables. The current source bytes also matched the inspected wheel and retained
ledger; the reviewer re-read the files to check for changes.

This establishes consistency of the currently retained files, not proof of the
bytes present or executed when the earlier FDEC-315 processes ran. Their
comparison remains within the trusted VPS/root boundary; profile 7 also lacks
a nonce-bound process receipt. No model accuracy, permission, deployment or
release claim follows from this forensic check.
