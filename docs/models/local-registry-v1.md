# Local model snapshot registry

`fdemailclassifier_core::models` keeps a process-local selection of verified,
immutable snapshots from an existing, configurable cache directory. It does
not download models or write to the cache. An operator or separate trusted
installer places each file at `<lowercase-sha256>.gguf`; the expected digest
must come from an independently trusted manifest, not from the same untrusted
file. Linux and Windows are supported; other platforms fail closed when opening
a cache entry.

`Registry::prepare` opens the named regular file without following its final
symlink or reparse point, reads at most the configured number of bytes, and
verifies SHA-256 over the bytes actually retained. It returns an opaque
candidate tied to that registry. Replacing or modifying the source file after
preparation cannot change that in-memory snapshot. The root directory and its
parent directories are part of the caller's local trust boundary.

`activate` takes a candidate, the revision last observed by the caller, and
a caller-supplied validation function. It runs validation without holding the
registry lock and swaps only if validation succeeds and the revision has not
changed. `rollback` swaps the current and previous snapshots under the same
revision check. Views already held by callers keep their original bytes alive.
An invalid file, digest mismatch, rejected validation or concurrent change
leaves the active selection unchanged. Validation can complete before a
concurrent update causes `activate` to report a conflict; a caller that built a
tentative runtime during validation must release it on that error.

The selection and revision are process-local; they are not coordinated across
processes or automatically restored after a restart. The caller must configure
and revalidate its choice again when starting. Each prepared or retained
snapshot occupies memory up to the configured per-model byte limit; active,
previous, in-flight candidates and views can coexist. This limit is not a
total process-memory budget, so deployments must set it and bound concurrent
requests appropriately.

On Linux, `Snapshot::seal_for_native` can copy verified snapshot bytes into an
anonymous file protected against writing, resizing and seal removal. The
returned object owns the descriptor; its `/proc/self/fd` path is valid only
while that descriptor remains open. This creates another model-sized memory
allocation and can fail under resource pressure. It does not create an
inference admission token.

This registry verifies bytes only. Its validation callback is a handoff for
separate model compatibility, rights and consent checks; returning `true` is
not evidence that those checks occurred. The registry does not currently issue
`inference::AdmittedModel` or activate a trained model in FDFiles. A future
integration must bind independent authority to the exact snapshot and protect
the native backend's file for its complete load/use lifetime. The synthetic
Linux cache-to-backend test demonstrates that handoff, not production admission.
