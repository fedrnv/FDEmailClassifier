# Selected-provider review evidence recovered

On 2026-12-03, the owner supplied four additional private files. Their
downloaded SHA-256 identities are:

| File | SHA-256 |
| --- | --- |
| Encrypted handoff authority container | `d21d2dcd40426816109cef3514e43450e78a76ebbce9284148d703383e1eff7a` |
| Review and source-rights archive | `40e9887c2147931efcc3f3644cf136814b688db8dc53ca1a9c2276d73bc658d6` |
| Historical routing study | `5b409fc191267bd0d240d8f7c42dac762154e13e57b1fd519c84c41874348f7e` |
| Authority-container unsealing script | `f06531e8881300688465cb6dc32537edf5c746ef444bf17225fb502bbfb07e53` |

The four files are retained beneath an existing protected local directory;
its newly created child inherited access only for the current administrator
and SYSTEM. The review ZIP passed its CRC check and every one of its 25
indexed payload hashes matched its checksum list. That list is an integrity
check of the supplied archive, not independent proof of authorship.

The raw bytes of each selected fit's supplied training-review evidence
matched the `evidence_sha256` in its previously HMAC-verified historical
training review. One supplied consensus receipt likewise matched the evidence
digest in both historical baseline reviews: three distinct files match four
signed review payloads. These documents were absent from the earlier bounded
archive search. The matching documents describe reviewed proposals, and all
three explicitly record `approved_for_training: false`; their associated task
records describe separate subsequent admission. This flag must not be recast
as a finding that later signed reviews are invalid, nor as permission by
itself. An HMAC and evidence hash do not independently establish the identity
of reviewers or the continuing applicability of a historical review.

Thirteen supplied producer-source documents were compared byte-for-byte with
each already verified private producer Git revision: all 13 exist and match
the 1234 producer; 11 exist and match the earlier 833 producer, with two not
present at that earlier revision. None of the documents present in either
revision differed. Source audit scope, individual consent, current review
anchors and model-use rights remain distinct checks. The owner states that no
separate FDFiles deployment approval or newer selected-run consent/reviews was
found; no such approval is inferred here. The existing public weight policy has
no approved entries.

The recovered historical routing study matches its independently recorded
expected hash. Its `compose` chooses the first classified result among topic,
action and priority inputs as a fallback for any unavailable input when its
fallback flag is enabled; with no classified input it returns none. It assigns
unknown security fields in that study. This is a validation-study composition
rule, not proof of production timeout, cancellation, malformed-output or
revocation behavior. The current conservative runtime still requires both
providers and has not been changed. A later task-scoped change would need to
bind the correct route and independently test its complete failure semantics.

The owner reports checking both handoff HMACs on the Mac; the encrypted
container has not been opened or independently checked here because its
separately held password has not been transferred. No private records, key,
password, model weights or recovered study source were added to Git. No corpus
replay, actual model inference, public release, FDFiles activation or task
closure is claimed.
