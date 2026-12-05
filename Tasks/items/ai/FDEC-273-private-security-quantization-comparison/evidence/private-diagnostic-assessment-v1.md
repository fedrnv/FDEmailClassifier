# Scoped private quantized security diagnostic assessment

This assessment on 2026-12-05 concerns only a closed engineering comparison
on the owner-authorized private Linux VPS. The inputs are a fixed, finite set
of newly generated artificial strings. The compared artifacts are the exact
selected F16 base encoder, its two FDEC-267 private derivatives, and the two
selected original specialist heads and their selected calibration files. The
user requested model optimization and authorized use of this VPS. This is not
a legal opinion, a signature, a production use grant or a release decision.

The previously reviewed [FDEC-265 private assessment](../../FDEC-265-selected-classifier-synthetic-cpu-smoke/evidence/private-diagnostic-assessment-v1.md)
covered a separate, single synthetic full-classifier diagnostic with the
original artifacts. [FDEC-267](../../FDEC-267-private-quantized-model-comparison/evidence/private-quantization-assessment-v1.md)
covered bounded component conversion and synthetic probes, without accepting
the specialist-head and calibration combination. FDEC-272 allowed startup
measurements, not inference with unqualified hashes. None is rewritten or
represented as a general grant for the present test.

The Qwen base is identified by the pinned Apache-2.0 audit in
`training/baseline/MODEL-AUDIT.md`. FDEC-266's
`private-pilot-decision-supplement-v1.md` retains unresolved issues about
possible Gemma-derived source terms and later calibration-source identities.
The exact two head and calibration hashes are bound by the authenticated
selected description and recorded in FDEC-265/266; the FDEC-267 protected
conversion record separately identifies the two derivative encoders. Those
checks establish bytes and lineage evidence, not clearance for every use.

A separate agent session `synthetic_rights_review`, requested by the owner
for independent model-rights review, independently inspected these records
and the referenced Qwen and Gemma terms. It identified no concrete prohibition
on this new private, artificial-input-only numerical test, while noting that
the old assessments do not already grant it, the calibration-source and
derivative questions remain unresolved, and the review is not a human legal
opinion. The reviewer did not run inference or independently verify every
underlying source record. This scoped decision relies on that bounded finding,
the existing exact-identity evidence and the owner's standing instruction;
it must be revisited if a material applicable restriction emerges.

The non-shipped standalone probe must verify exact identities and retain each
encoder in a sealed anonymous file; use only the same low-level feature
function and a fixed artificial corpus; and run CPU-only, one variant at a
time, in a root-private bounded environment without network sockets or swap.
The original Rust `SecurityHead` and `SecurityCalibration` arithmetic may
consume the resulting protected vectors after validating exact artifact
hashes. No corpus strings, individual vectors, individual scores, real mail,
historical rows, credentials or weights are published. Rehash originals and
derivatives after use. Do not modify the production identity guard.

The separate probe does not execute the full `extract_features` path or its
production hash/token guard; its outputs cannot qualify that path, establish
quality on mail, authorize deployment or justify redistribution. In
particular, `FDEC-087/.../selected-specialist-control-identity-v1.md` records
that the prior evaluation's two security heads abstained on all 11 positive
examples; matching a baseline with that limitation does not prove security
protection. Existing rights, calibration, current-authority, real-mail and
release gates remain open.
