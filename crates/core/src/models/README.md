# Local model snapshot memory

`Registry::with_budget` takes a maximum size for one snapshot and a total
budget for all snapshots created by that registry. `Registry::new` preserves
the original constructor and defaults the total to three times the per-model
limit. Active, previous, prepared and externally retained views share the same
accounting; cloning a view does not copy its snapshot. A reservation is released
only when its last owner is dropped. A full budget returns `BudgetExceeded`
without changing the current selection. Preparation rejects a file whose length
changes during its bounded read and verifies the requested digest before use.

The budget accounts for snapshot vector capacity, including in-progress reads.
Linux sealed copies and Windows native staging also reserve their file length
against the same budget until the last library-managed lease is released. Allow
capacity for both the in-memory snapshot and its staged copy. It is not a
process-wide RSS cap: independent registries, native model contexts, allocator
and kernel overhead, page rounding and descriptors opened independently by a
caller are separate resources. Cache
checksums are not authority to use a model, and the registry does not issue
production model-admission tokens.

`SelectedRegistry` prepares the two provider models, the base encoder, two
prompt descriptors, two security heads and their two calibration documents as
one snapshot. Cache files are named by SHA-256 with `.gguf`, `.json` or
`.safetensors` extensions. It checks each file's digest, prompt descriptor
format and canonical digest, head layout, and head-to-calibration digest. All
nine snapshots share the configured aggregate budget; two prompt files with
the same digest are currently read and budgeted twice. Atomic selection and
rollback retain complete bundles and held views, never a mixture of revisions.
`prepare_verified` additionally checks the hashed producer selection description
against the selected route, prompt-contract hashes and security artifact hashes.
That description does not itself bind the bytes of the GGUF model files.
`ManifestSelection` can derive those identities and expected file lengths from
the original evaluated-manifest format and bind them to the selected
description; preparation also checks every snapshot length before activation.
The caller supplies an independently trusted manifest digest. An alternative
`from_authenticated_manifest` verifies the producer HMAC with a caller-supplied
32-byte key before deriving the same identities. Its supported canonical JSON
subset is ASCII with integer numbers; unsupported forms fail closed. Neither
method establishes current use authority, licensing or inference admission.

The caller supplies the expected identities and must independently authenticate
their source and their relationship to the selected package. The registry does
not inspect GGUF semantics or grant consent, licensing, model compatibility or
numerical qualification; it cannot construct an inference-admission token.
Native contexts consume resources outside the snapshot budget; Windows staging
also needs physical disk space despite its reservation.

On Linux, `SelectedSnapshot::seal_for_native` prepares three sealed files as one
set. Partial failure releases the copies and their reservations. A caller that
independently duplicates a descriptor can keep the underlying file alive after
library leases are dropped, outside the registry's accounting.

On Windows, `Snapshot::windows_for_native` creates an exclusive, delete-on-close
file on a fixed local NTFS volume, with a protected DACL for the current user
and LocalSystem. It verifies the staged bytes and returns an opaque read-only
handle; callers cannot reopen the path to change or replace the file. The native
consumer must retain the library-managed lease until all of its duplicate
handles and mappings are closed. Duplicated file handles share a file position,
so loading must be serialized and the position reset before use. The internal
native loader holds an exclusive use guard for the lifetime of the loaded
model. This mechanism does not grant model-use authority.

On Windows, `SelectedSnapshot::windows_for_native` stages all three selected
model files as one set. If any staging step fails, the partial set is dropped
and its files and budget reservations are released. Each returned handle can
outlive a later selection change and retains its own reservation. The complete
set still requires independent authority and admission before inference.
