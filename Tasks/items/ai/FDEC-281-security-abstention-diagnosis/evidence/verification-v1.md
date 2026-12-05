# FDEC-281 synthetic security abstention diagnosis

FDEC-280 returned `unknown` from the corresponding security head for all eight
intended phishing examples and all eight intended spam examples in F16, Q8 and
Q4. This task replayed the same protected, invented inputs through the exact
selected encoders, original specialist heads and unchanged calibration, using
a standalone low-level feature probe and the existing Rust specialist APIs.
Author-intended groups are not independent ground truth. The operation and
privacy boundaries are recorded in [the scoped assessment](private-diagnosis-assessment-v1.md).

## Observations

For every format, both heads placed all 16 intended phishing and spam examples
inside their calibration's `uncertain_band`. None of those 96 head decisions
was unsupported, unmeasured, outside the validation range, clear or flagged.
On the eight ordinary examples, the phishing head returned clear for all three
formats. The spam head returned clear for seven and uncertain for one in F16
and Q4, and clear for all eight in Q8. All 144 standalone wire decisions
matched the corresponding retained full-runtime FDEC-280 decisions.

These observations make the uncertainty band a consistent explanation of the
earlier results; they do **not** prove that the earlier full runtime used
identical vectors or reached the same internal abstention reasons. FDEC-280
retained only the wire decisions, not its internal vectors or reasons. A
separate agent checked that the relevant security arithmetic and native feature
extraction source matched between the diagnostic and FDEC-279 runtime source.
It also confirmed that a successful full-profile FDEC-280 response requires
the security guard, feature extraction and both heads to succeed. The standalone
probe itself does not execute the production guard. Matching `unknown` values
therefore cannot establish identical internal causes or accuracy on real mail.

An independent agent separately parsed the protected heads and calibration,
recomputed the float32 dot products and decisions, and reproduced all grouped
reason and mismatch counts. Its session shared the workspace and VPS; it was
not an external organization. No individual outputs, features, scores, input
texts or protected model identities are published. Do not remove or relax the
uncertainty band based on these 24 synthetic examples.

## Verification

| AC | Local evidence | Result |
| --- | --- | --- |
| AC-01 | `verify_and_prepare.py --before` and `--after`; compatible binding in `prepare_corpus.py`; exact retained input and model identities; private synthetic assessment | PASS. The same canonical invented corpus, retained cases, encoders, heads and calibrations were checked before and after. No production authority is implied. |
| AC-02 | `run_matrix.py`: technical random model preflight, then F16/Q8/Q4 standalone probe units | PASS: each unit processed 24 inputs and reported no memory-limit, OOM or OOM-kill events; all 144 head decisions matched the previously recorded full-runtime wire decisions. |
| AC-03 | `run_score.py` and corrected Rust `score-v2`, followed by `independent_reason_recount.py` | PASS: all grouped counts and per-format mismatch totals agree. The two computations use the same protected vectors and are not independent model runs. |

Every encoder unit used a 5 GiB memory cap, no swap, two CPUs, a 128-task cap,
private networking, restricted socket families and a 900-second limit; the
worker checked its live limits, network namespace, socket denial and inherited
descriptors. The scorer ran separately with a 1 GiB limit and zero swap. The
technical preflight was a random model, not a trained classifier. The test
`test_sealed_input.py` passed synthetic checks for wrong identity and length,
immutable sealed model and corpus descriptors, and descriptor cleanup. Python
syntax checks and shell syntax checks passed locally or on the VPS.

The first input-preparation process failed because system Python and the
binding used incompatible versions; it performed no inference. The corrected
split-interpreter approach and the failure are documented in
[interrupted preparation](interrupted-preparation-v1.md). A first scorer was
built but never run: independent review found its assertion messages could
expose private hashes on failure. The separate `score-v2` candidate uses static
assertion messages, was rebuilt from the same verified source archive and ran
with protected stderr. The earlier unexecuted scorer and both builds remain
private. No model input or case was retried after a failed inference.

The exact model and private runtime data, case records and feature vectors
remain on the owner-authorized VPS. There was no real mail, threshold change,
training, pruning, CUDA, public weight distribution, deployment, release or
FDFiles integration. Real-mail authority and the observed lack of positive
security decisions remain open.
