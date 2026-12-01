# Terminal training checkpoint: bounded current-grant comparison

On 2026-12-01, a read-only in-memory comparison examined the separately
preserved step-1500 terminal training checkpoint, its revision-9 consent and
training review, and the authenticated revision-10 consent ledger. The signed
training review binds the revision-9 consent and split receipt; the receipt
matches the exact split manifest bytes. The checkpoint metadata receipt has a
valid consent-authority HMAC and binds that same consent, split receipt and
training review. This inspection did not decode checkpoint state or replay
training, split construction, reviews or model evaluation.

The authenticated historical split has 1,950 training assignments, 330
validation assignments and 150 test assignments. Every training and validation
assignment appears in revision 10 with the same consent identity, `granted`
status, both recorded purposes and an unexpired per-record grant. The 150
assignments absent from revision 10 all belong to that historical test partition.
Revision 10's ledger validity included the inspection time and ends at
2026-12-05T20:44:07Z. These are aggregate grant comparisons, not a substitute
for replaying the source, inventory, annotation, review and split admission
contracts or a statement about consent after that expiry.

This terminal checkpoint is not the final evaluated classifier selection. The
previously authenticated final package selects two earlier providers,
`1234_step960` and `833_step650`, plus the recorded security specialists. Its
signed candidate manifest still records `windows_return_verified: false` and
does not grant public model release. Its provider dataset manifest records
aggregate training counts and source descriptors, without per-record identities.
The signed final manifest binds the exact selection bundle from the protected
held-out replay archive. These facts do not prove that the selected providers'
individual training records or their reviews pass current admission, and the
terminal step-1500 checkpoint must not silently replace the selected evaluated
providers.

No email bodies, raw records, keys or model payloads were written to Git or
printed. No new corpus inference, model export, public redistribution or FDFiles
activation occurred. The original revision-2 formal return remains separately
blocked, and any route using another trained artifact must independently meet
the accepted handoff, current rights, provenance, review and quality criteria.
