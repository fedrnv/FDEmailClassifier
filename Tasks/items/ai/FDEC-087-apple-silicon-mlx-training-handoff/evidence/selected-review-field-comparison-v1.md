# Selected-provider review field comparison

On 2026-12-03, the owner-requested independent technical review identified the
absence of a trusted selected-bundle issuer as a separate runtime integration
gap. A fresh agent session can independently review code and evidence; it
cannot attest to non-OpenAI authorship of training labels, prompts or reviews.
That distinction does not by itself invalidate an existing genuine review.

At published classifier source `8a0a935d3be1bec5bbb7391d8e176bca35198f53`,
the two selected providers' historical review payloads from the protected
training-evidence archive were compared in memory with the supplied revision-9
training-review and revision-10 baseline-review payloads. Earlier signature
and anchor verification and its limitations are recorded in
`selected-provider-training-evidence-v1.md` and
`selected-provider-current-review-boundary-v1.md`. This is an equality test,
not a new signature verification or an assertion of semantic equivalence.

For **both** selected providers, comparing historical training reviews with
the supplied revision-9 training review found different inventory, consent,
split-receipt, annotations and review-evidence digests; the training prompt
digest and reviewer-kind field matched. Comparing historical baseline reviews
with the supplied revision-10 baseline review found different inventory,
consent, split-receipt, annotations and review-evidence digests; reviewer-kind
matched. The four historical reviews and the supplied current-review payloads
state an expiry of `2026-12-05T20:44:07Z`. A matching prompt or reviewer-kind
alone does not establish that the differing datasets or reviews are equivalent.

As a bounded search, 90 archive members of at most 5 MB each, excluding Git
bundles, were hashed as raw bytes; JSON members were also hashed after sorted,
compact UTF-8 serialization. None matched the four historical review
`evidence_sha256` values. This does not prove that the underlying independent
review was absent, invalid or generated with these hashing conventions; the
signatures attest only to the envelope under the applicable key, not to the
real-world identity or contents of the cited evidence.

The comparisons printed only equality booleans, reviewer-kind and expiry; no
email, label, record identity, key or password was printed or committed. No
consent, independent review or new signature was created, and no trained
weight, email inference, model release or FDFiles activation was performed.
The exact current-admission, handoff-receipt and quality boundaries remain
open. Do not repeatedly request the archives already supplied by the owner.
