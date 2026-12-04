# Advisory classification engine

This development interface renders the Qwen chat template and the fixed training
system prompt, bounds input and retries, validates complete v1 JSON, and returns
an abstention on invalid or incomplete generation. Email angle brackets are JSON
escaped to prevent user text from becoming chat control tokens. This changes the
textual representation of such inputs, so model quality parity is not assumed.

Predictions are uncalibrated hard labels, not probabilities or authorization
to operate a mailbox. Model admission, verified calibration and integration with
FDFiles are separate work. The native context must accommodate at least the input
plus 512 output tokens; its default 512-token context is insufficient. Neither
the real trained model nor private emails are included in these tests.

The security module provides the selected specialists' canonical input,
bounded CPU feature interface, F32 linear-head parsing and validation-band
arithmetic. It checks artifact digests and binds scores to their head, but
the caller must independently establish the model, head, calibration, input,
language and current authority. A digest by itself is not admission. Unsupported
languages, absent scores and uncertain or out-of-range values abstain. No
probability is inferred. The implementation and numerical tolerances have only
been checked with synthetic fixtures; real-model admission and qualification
remain open. For the selected Qwen vocabularies, inputs containing `<` are
rejected to prevent special-token injection without changing evaluated text;
ordinary `>` quotation characters are preserved. Callers must bind the actual
models to the verified selected vocabularies, including the
encoder. This check is not sufficient for an arbitrary model vocabulary.

Selected-route general fields and specialist decisions can be composed into
the advisory v1 schema. An absent or abstained specialist is `unknown`, and
malware remains `unknown`; general-provider security labels are not reused.
The caller must bind all inputs to the same admitted bundle and request. The
result is data only and does not perform any suggested mailbox action.
