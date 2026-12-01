# Selected-provider current review boundary

On 2026-12-01, an in-memory comparison of the two previously authenticated
historical split manifests found that their 150 test record identities are
identical. Their 330 validation identities are also identical, the 833
training identities of FDEC-215 are a subset of the 1,234 FDEC-223 training
identities, and there is no cross-role identity overlap between the splits.
No record identities or private data were printed or committed. This refines
the previous evidence: the absent historical test records are one shared set
of 150, not an asserted total of 300.

The supplied revision-9 training-review anchor binds the signed revision-9
consent snapshot, not the current revision-10 consent snapshot. The supplied
revision-10 baseline-review anchor binds revision 10. Neither selected fit's
historical training-review anchor equals the supplied revision-9 training
anchor, and neither historical baseline-review anchor equals the supplied
revision-10 baseline anchor. Equality here is canonical signed-envelope
identity, not a judgment about reviewer competence or new consent. The review
and consent HMACs were authenticated in earlier evidence; a still-unexpired
historical review does not satisfy the exact current-anchor binding.

The accepted return path re-admits both training and test inputs and binds the
original handoff input hashes. Consequently, authenticating historical
evaluation output or comparing a subset of current grants alone cannot satisfy
the current accepted return contract. The original revision-2 handoff is a
separate blocked case; the owner previously reported no newer signed authority
for its original 277-record inventory. No replacement authority, review or
consent was created and no inference was run.

The owner was asked whether a later original signed ledger and corresponding
review anchors exist for the distinct selected-fit test set. Such documents,
if supplied, still require signature, predecessor, inventory, review and
current-admission verification; their existence alone does not close the
historical handoff. The distinct handoff receipt keys remain unverified; a
bounded search of already staged protected project handoff keys found no match.
No keys or private data were exposed.
