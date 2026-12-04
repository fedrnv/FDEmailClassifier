# Selected specialist calibration scope links

At published classifier base `22a704b7c919e9943ded13aee96db0e52321f6ba`,
the previously supplied selected-provider evidence and held-out replay archives
were examined read-only. Their byte SHA-256 values were checked against
`d35fc0a427a9198c6398d884fd8fd01f015185fefb28122489af67a201978a3c` and
`3dbd7e4cf4a220c83ec0aaf844c41d21703f974acc87a8cb6b1aec63fc87713b`.
The earlier authenticated selected manifest, SHA-256
`c5c9711c7c0e2fb8155ca8337cccf50c16de0e2300179540e1af407c8f024689`,
binds the exact classifier, dataset manifest and calibration bytes used here.
These are integrity and documented-lineage checks, not a new HMAC verification.

Both specialists' `measured_authority_scope_sha256` equal the
`specialist_scope_sha256` in the held-out specialist isolation report and its
byte-identical replay. Each report's SHA-256 is
`e0d2b7fb88cbfc857a6c5b316fc1ebf385bc5533a58148a154717534a784e8b0`.
The report records combined role counts of 9,811 train, 2,107 validation and
1,653 test, with original roles retained, no role overlap and no corpus-text
replay. Those are report assertions and references, not an independently
replayed row comparison or current permission.

The selected specialist scope, classifier and calibration agree on the
following validation counts:

| Specialist | Prior plus added validation rows | Measured rows | Positive | Unmeasured |
| --- | ---: | ---: | ---: | ---: |
| Phishing | 2,070 | 2,006 | 94 | 64 |
| Spam | 1,513 | 1,378 | 166 | 135 |

The unmeasured values are not negative labels. Counts describe calibration
scope; the distinct final held-out quality and its limitations remain in
`mac-training-and-held-out-quality-2026-11-27.md`.

The selected description identifies FDEC-231 and FDEC-232 by exact source and
report hashes. Those two commit objects were absent from the current public
repository and the three already supplied producer/terminal Git stores. Exact
fetches of the two object IDs from the public remote returned `not our ref`;
the checked supplied archive inventories likewise contained no corresponding
report paths. This is a bounded availability finding, not proof that the
reports do not exist. An earlier original selection links its validation role
to the triage source, but the available later scope metadata do not establish
the identities or licenses of every added specialist validation row. No
clearance or prohibition is inferred from this gap.

An independent agent separately confirmed the document links and limits. The
local read-only checker SHA-256 is
`2fc7b33334b0a4ff4cd038a4f3bb4fc4823f2fc11fd7d6f937e6fa4f63a66a31`;
`python -B <checker> <training-evidence.zip> <held-out-replay.zip>` passed.
It checked archive hashes, selected-manifest file hashes, report equality and
aggregate count relationships, and did not open individual source rows or run
models. The protected owner-readable supplement has SHA-256
`44ec2335880d1b38fe12678698eaeb8d3bb696e76afeba5660111b1d235dedad`.
No keys, email, private rows, model payloads, new consent or authorization were
printed or committed. Actual rights, current authority, selected-bundle
admission, real-mail use, FDFiles activation and release remain open.
