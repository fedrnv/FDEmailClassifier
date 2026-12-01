# Selected-provider training evidence

On 2026-12-01 the owner supplied a protected training-evidence archive with
SHA-256 `d35fc0a427a9198c6398d884fd8fd01f015185fefb28122489af67a201978a3c`.
It contains 90 indexed files plus its README and checksum list; all 90 indexed
files matched the supplied SHA-256 list. The archive and two source bundles were
retained in a newly created owner-protected local directory, whose access
control was verified. No labels, private records, keys or model payloads were
committed or printed.

The exact selection bundle matches the bundle bound by the previously
authenticated evaluated-package manifest. For each selected provider, its
handoff's canonical digest, training-context digest, source revision,
checkpoint receipt bytes and fit-verification bytes match that selection.
Each source bundle matches its handoff's recorded SHA-256 and advertises the
recorded source revision when inspected with `git bundle list-heads`. Each
owner transition is bound to the corresponding handoff and its canonical digest
matches the fit-verification record. These checks do not independently prove a
physical machine switch or replay the historical training.

Both historical consent envelopes, both checkpoint receipts and both training
review envelopes have valid HMACs under the already verified consent authority.
Checkpoint receipt payloads match the supplied metadata; each split-manifest
file matches its receipt and binds the historical signed consent. The review
binds the historical consent and split receipt, and the checkpoint context
binds that review, receipt, consent, annotation and prompt digests. Both
handoff configurations equal their checkpoint context configurations. For
FDEC-215 this equality checks the fields in the supplied originals; it does not
invent an absent standalone `effective-config.json`.

At `2026-12-01T20:23:02Z`, the separately authenticated revision-10 ledger
was within its validity interval, ending `2026-12-05T20:44:07Z`. Every
historical split assignment was bound to its corresponding signed historical
grant. The aggregate comparison with revision 10 was:

| Fit | Training grants matching current | Validation grants matching current | Historical test assignments absent from current |
| --- | ---: | ---: | ---: |
| FDEC-215 / `833_step650` / revision 7 | 833 | 330 | 150 |
| FDEC-223 / `1234_step960` / revision 8 | 1,234 | 330 | 150 |

Matching requires the same consent identity and evidence digest, granted
status, both recorded purposes and an unexpired current grant. This is a
bounded comparison, not a current full admission: the producer's active
consent contract requires the exact current snapshot, and the historical
signed reviews bind their respective historical snapshots. Missing grants are
not treated as either revocation or permission. No historical test data was
replayed, and the two sets of 150 were not asserted to be disjoint.

The handoff manifest digests are authenticated by the selected bundle, but
the two distinct handoff receipt HMACs have not been independently checked:
their authority keys did not match the two separately supplied handoff keys.
This is a missing verification, not a finding of an invalid signature. The
archive supplies compact inventory manifests, not a complete replay of source
admission, annotations, independently reviewed prompts or dataset rights.
The separately documented revision-2 formal return remains blocked. No actual
return acceptance, new inference, public model release, FDFiles activation or
task closure is claimed.
