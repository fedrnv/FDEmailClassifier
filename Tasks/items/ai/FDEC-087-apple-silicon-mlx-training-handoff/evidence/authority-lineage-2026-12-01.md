# FDEC-087 consent authority lineage on 2026-12-01

The owner supplied the original signed ledger revisions 4–8 and the training
and held-out authority archives through the authorized private share. The
received ZIP SHA-256 values were:

- revisions 4–8: `1faa60c18eda3888661b8285403c47f1bfac94c39b7cb5031404d3f2f3eda8b5`;
- revision 9 training authority: `24c4f8bb9c937c8b64017baff101113158517fd0ec1e4b174f0d087918a9d5c6`;
- revision 10 held-out authority: `4b633cbe27d8e3bd1e93c633d2008d22ec8e419dfca89f4fe593588062b90ba9`.

The earlier revision 1–3 archive remains identified by SHA-256
`0311358f3205192d6bfbfafd337fee022530e636d991b8df38cc98ac3025d825`.
Read-only, in-memory verification rejected duplicate JSON keys, checked archive
member paths and sizes, checked every revision's canonical digest against its
filename, verified all ten HMAC signatures, and confirmed every predecessor
link from revision 1 through revision 10. The revision-9 and revision-10
`current.json` files equal their respective revision files byte for byte.
The revision-9 training and baseline reviews and the revision-10 baseline review
have valid signatures and bind their respective ledgers. Their recorded review
expiry is 2026-12-05T20:44:07Z. These are authentication and linkage checks,
not verification that every training or evaluation input is currently admitted.

The revision-10 ledger also exactly matches the signed consent in the previously
transferred held-out replay ZIP. The authenticated consent in the previously
transferred terminal training checkpoint is revision 9, which is the direct
predecessor of revision 10. No private dataset rows, credentials, signatures or
keys were written to this repository.

The earlier formal handoff and original returned evaluation are a distinct
historical artifact: the authenticated handoff binds revision 2, its original
inventory and its historical training review. The later training and held-out
review anchors do not equal those bound to that return, and revision 10 has a
different inventory. Of 277 revision-2 record identities, 223 occur in revision
10; all 54 absent records belong to the historical test partition. All 277 occur
in revision 9. Absence from the later inventory does not by itself establish
revocation, but the current admission contract does not permit treating the
historical snapshot or reviews as current. No archive or anchor was overwritten,
no consent was created or inferred, and no new corpus inference was run.

The original Windows workstation's Ubuntu WSL2 failed to create its VM with
`ERROR_TIMEOUT`; one bounded WSL service restart with the distribution stopped
and a retry also timed out. To authenticate the new evidence without moving its secret, the
stopped WSL virtual disk was opened read-only using locally installed Dissect
VHDX and ext filesystem parsers. Their exact downloaded wheels were checked
against official PyPI hashes; the parsers were used locally, not redistributed.
The original secret was read into process memory only. The new archives remain
in the authorized private share, rather than being extracted into the historical
producer checkout or an unverified Windows private directory.

The lineage gap is resolved; safe current admission of the historical return,
the WSL host recovery, FDFiles integration and stable release remain open. Resume
only with a verified current authority and review for the exact historical inputs
or another explicitly qualified path preserving the consent and provenance
contract. The current record does not authorize replacing the formal return with
the distinct evaluated model package or weakening admission.
