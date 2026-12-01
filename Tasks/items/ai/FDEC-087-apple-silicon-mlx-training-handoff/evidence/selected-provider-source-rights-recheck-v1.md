# Selected-provider source rights recheck

On 2026-12-01, the three source identities in the supplied protected
`full-fit-source-provenance.json` were compared against the authenticated
historical split manifests for FDEC-215 and FDEC-223. Each historical split
contains six source-grant entries: the same three source identities for
`commercial_training` and `evaluation`. All six source identity and
historical audit digests per split match the corresponding entries in the
supplied provenance record. That record identifies a different handoff and
must not itself be treated as independent proof that either selected fit's
complete inventory was replayed.

The current checkout's production `training_boundary.assert_training_source`
was invoked read-only for each of those three exact source identities and
both purposes. All six source-and-origin admissions succeeded for each fit.
This check reads source policy and audit evidence; it does not replay source
data, establish consent, evaluate quality or clear redistribution of weights.
The supplied source-provenance record also explicitly withholds public weight
distribution approval.

The resulting current source descriptors and audit bindings were compared
using the same source-specific rules as `split_data.plan_manifest`. For each
fit and both purposes, the Sinabis and seed source descriptors and audit hashes
match the historical split. For the Gemma source, both the descriptor hash and
audit hash differ from those in the historical split. This is a changed
source-policy binding, not by itself a finding that either audit is invalid or
that the publisher's source changed. Current source-only admission succeeds,
but it cannot by itself reproduce the historical split's source-grant fields.
The exact producer, current consent, independently reviewed inputs, inventory
and complete split replay still require their own accepted verification.

No email, annotation, source records, model weights or keys were printed or
committed. No new corpus inference, model release, FDFiles activation or task
closure occurred.
