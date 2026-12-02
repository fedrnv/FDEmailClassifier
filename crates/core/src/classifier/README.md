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
