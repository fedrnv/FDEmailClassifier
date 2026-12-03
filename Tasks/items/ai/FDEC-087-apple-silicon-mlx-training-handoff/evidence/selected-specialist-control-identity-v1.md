# Selected specialist control identities

On 2026-12-03, the selected classifier description in the previously
authenticated evaluated package was compared with the historical FDEC-161
and FDEC-181 verification documents in the authenticated `1234_step960`
producer Git revision. The selected phishing-head weight SHA-256 exactly
matches FDEC-161's recorded trained head; the selected spam-head weight
SHA-256 exactly matches FDEC-181's recorded trained weight. The selected
package's listed payload hashes had been verified earlier in
`original-host-evaluated-model-v1.md`.

| Specialist | Selected and reported weight SHA-256 | Historical control |
| --- | --- | --- |
| Phishing | `3986d55f8b83e5a56ead33692b2017c59a4e173092d3e4818ec2ec36df6314d8` | FDEC-161 matched active-label refit |
| Spam | `8712e96ea778f99e61f9fc0fe115f90c9e262a0addd9a460f9b6fa70d802af71` | FDEC-181 expanded spam refit |

The immutable producer report byte SHA-256 values are
`2e2dbed83ef238d8125b2106b4167ae9659aa3101b3f8c57536541597d355fa2`
for FDEC-161 and
`a7f4b1577879b27d272d1d6e37caeb5c298cacfa4e9ad11939512ebcd04bf72e`
for FDEC-181. The first reports a 771-record phishing fit with 25 positives;
the second reports a 486-record spam fit with 15 positives. They also describe
independent historical supervision and restricted private artifacts.

This corrects the interpretation in the immediately preceding
`selected-provider-source-roles-v1.md` checkpoint: larger training-support
counts in the selected package's broader source-scope metadata do **not** by
themselves establish different fitted weights. The exact selected weight hashes
identify the earlier control weights. The broader metadata and selected
calibration still need their own interpretation; exact weight identity does not
prove that every later validation scope or calibration is identical to the
original control. No selected-input lineage or current permission is inferred
from the larger counts alone.

The two control reports identify historical train masks and authority bindings,
but this comparison does not replay their source records or independently
establish current consent, rights or FDFiles deployment eligibility. In the
separate final 1,653-record held-out evaluation, both specialists abstained on
all 11 positive spam/phishing examples; the small positive counts do not measure
a general population error rate. No real email, key, model payload or private
label was printed or committed; no trained model was run and no task was closed.
