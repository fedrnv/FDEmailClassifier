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
It is not a process-wide RSS cap: independent registries, native model contexts,
allocator overhead and sealed Linux file copies are separate resources. Cache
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
The caller supplies an independently trusted manifest digest. This checks exact
bytes, but does not verify the manifest HMAC or current use authority.

The caller supplies the expected identities and must independently authenticate
their source and their relationship to the selected package. The registry does
not inspect GGUF semantics or grant consent, licensing, model compatibility or
numerical qualification; it cannot construct an inference-admission token.
Loading and sealing large native model files also require separate memory or
disk resources outside the snapshot budget.
