# Interrupted initial F16 case

The initial private FDEC-280 controller was stopped after independent technical
review identified shortcomings in output-directory validation, runtime import
isolation, request-error accounting and resource-evidence accounting. At the
stop, its F16 case had recorded 15 of 24 invented inputs, all schema-valid and
with no recorded request errors. The F16 unit and its controller were confirmed
inactive before any Q8 or Q4 case started. The partial result remains root-private
on the authorized VPS and is not omitted from the task history.

The corrected harness uses checked root-owned directories and exclusive,
no-follow output creation; a clean environment and isolated Python imports;
verified wrapper and extension identity; explicit error and memory accounting;
and bound before/after input attestations. It reuses the same invented corpus
for the corrected full run, so any repeated F16 examples are not independent
replicates. The earlier partial output is reported separately and is not merged
or counted as extra cases. This is a changed execution candidate after a
review-triggered interruption, not an unchanged retry or a production admission.

The first corrected F16 preflight stopped before model preparation because the
checked Python wrapper had CRLF line endings while the published source identity
uses LF normalization. The verifier was changed to compare normalized bytes;
new preflight records and units then passed for all three formats. Following
additional import-cache and source-attestation hardening, the final pinned
input verification and a fresh set of three isolated preflights also passed.
The failed
preflight remains in protected storage and was not counted as a model result.
