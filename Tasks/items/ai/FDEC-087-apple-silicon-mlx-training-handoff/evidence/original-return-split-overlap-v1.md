# Original return and selected-fit test overlap

On 2026-12-01, a read-only in-memory comparison examined the historical
formal return and the previously authenticated selected-fit evidence. The
original handoff manifest and receipt were authenticated with its authority;
the original signed consent was authenticated with the verified consent
authority. The original split manifest bytes matched their receipt, the receipt
matched the handoff's canonical split binding, and the original signed consent
matched both the handoff and split bindings. These checks are important because
the read-only virtual-disk recovery mechanism had previously returned incorrect
bytes for other files. Revision-10 consent was separately HMAC-authenticated.

The original historical split contains 57 training, 166 validation and 54 test
assignments. All 54 original test identities are absent from the revision-10
grant list. The selected fits have one shared set of 150 historical test
identities, all absent from that same revision. The intersection of these two
absent sets is 54: every original test identity is part of the selected fits'
shared historical test set. Only these aggregate relationships were printed;
no record identity, message, annotation or key was printed or committed.

Absence from a ledger is neither a finding of revocation nor permission. A
later signed snapshot for the shared set, if it exists, would still require
predecessor, inventory, purpose, validity and independent-review checks. It
would not automatically satisfy the original handoff's exact historical
snapshot and review bindings. No corpus replay, new inference, return
acceptance, public model release, FDFiles activation or task closure occurred.
