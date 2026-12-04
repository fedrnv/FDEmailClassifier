# FDEC-087 private-use review supplement

At published classifier base `b19f3d556e6771700f6ad92b0d9d5afa89bce7f2`,
the existing private-use decision materials were supplemented on 2026-12-04.
The supplement is a draft evidence synthesis, not a signed decision, legal
opinion, model admission, permission to process messages or release approval.
Its exact UTF-8 bytes have SHA-256
`970ece3017dbb2dc2e5c03080cf8f6b5811ca9ed1d4d2639f022d38b7ece7615`.
The protected owner-accessible copy contains no messages, private rows, model
weights, passwords or keys.

A read-only local script checked the supplied training-evidence ZIP against
SHA-256 `d35fc0a427a9198c6398d884fd8fd01f015185fefb28122489af67a201978a3c`
and the selected classifier description against SHA-256
`5406ce2eac1606d55371e0429e8fc820062c2887deb7c0456d7c1de5448c1249`.
For both security specialists, the exact calibration hashes and referenced
weight hashes match that description. Both calibration files declare a
validation-only fit and do not estimate probabilities. Their top-level fields
contain no source, inventory or review binding; this observation does not
establish that no such evidence exists elsewhere. The exact calibration
hashes are `0abde56d2b09dde97a95724817e0afbdbba84e6851e990c14399f4194764113f`
for phishing and `f128dfde32c3ae62e720bd08927d2db2cf28b6ebdf672cf6990b2a9072cc46b3`
for spam. The protected script SHA-256 is
`1e0b51e493826218193441b8c51124391be172426af629074cf0a73180ec4fdf`;
`python -B <script> <training-evidence.zip>` passed all eight checks. No
training rows, annotations, secrets, weights or email were opened by it.

A fresh independent agent session rechecked the protected VPS's recorded
FDEC-215/223 receipt results and both were true; this is a read of the
previously generated result, not a new HMAC verification. It reviewed the
formal return and consent boundaries and the historical FDEC-104 source
audit in the authenticated producer Git tree. That audit advanced a source
to further integration/review; it explicitly did not itself approve actual
training, evaluation or shipping the resulting model. The documented later
model-based label review must also be considered when evaluating its earlier
premises. The independent session does not decide legal rights or establish
the identity of historical human reviewers.

Formal return under FDEC-087 requires current admission of the exact historical
inputs. A separate private-use path for already produced weights would need
its own qualified rights, privacy and technical decision and would not close
the historical return. Neither absence of 150 shared historical test records
from revision 10 nor the owner request alone proves revocation or permission.
The signed review expirations recorded for these materials are
`2026-12-05T20:44:07Z`; applicability must be checked at the actual time of use.
Current trusted issuance, real-model qualification, FDFiles integration,
participant processing authority and public redistribution remain open.
No actual inference, real-mail use, new consent, signed decision or task closure
occurred.
