# Selected producer source audit lineage

On 2026-12-01, both previously verified private Git bundles were imported into
separate owner-protected local bare object stores. Each contains the exact
selected producer commit. Access control was rechecked after import; neither
store changes the public working tree or contains model payloads from this
transfer. `git bundle verify` had accepted both bundles and reported complete
history. Inspection and comparison below did not run historical source code or
read any corpus messages.

Both selected producer revisions contain the same historical Gemma source
adapter. Comparing each exact producer's `training/augmentation/gemma_source.py`
with the current checkout found two changed lines: the audit evidence path and
the audit document SHA-256. The pinned source identity, screening aggregate
SHA-256 and all other lines are unchanged. The producer's historical
`verification-v1.md` exists in the bundle and has SHA-256
`56eec0c97aaad94ba5eeb2875c3ab403cfd717bad9af4ed3fd904656046c9102`.
The current accepted verification document has SHA-256
`9671cf0248ed356e84781cc07f7b18074d4ef2bf9aeeb06005a9e19ab4d88ae0`.
The historical and current screening aggregate files both have SHA-256
`c94e31d7a8e211ef646fd24be00ccd6e890602871410bd57c1349d253d850dad`.

For each fit and both approved purposes, a temporary in-memory copy of the
current source descriptor was given the historical audit digest solely for
comparison. Its canonical digest then matched the historical split's recorded
descriptor digest, and the historical audit digest itself matched that split.
The current production source admission independently passed as recorded in
`selected-provider-source-rights-recheck-v1.md`. This explains the previously
observed mismatch without rewriting the split or claiming that source-only
admission substitutes for current consent or independent review.

The historical producer includes the FDEC-105 guarded source-integration
completion and its bounded verification. That evidence expressly leaves actual
consent and independent review as separate prerequisites; it does not license
arbitrary records, complete the original return or authorize weight release.
Current admission still recomputes and compares its source bindings, so the
historical and current audit digests cannot simply be treated as equal.
No input replay, new inference, release, FDFiles activation or task closure
occurred.
