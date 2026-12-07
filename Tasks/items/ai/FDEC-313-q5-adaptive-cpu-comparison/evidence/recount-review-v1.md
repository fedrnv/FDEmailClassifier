# FDEC-313 private recount review

An independent read-only review on 2026-12-07 checked the synthetic recount
and paired aggregate logic. Complete pairing requires the full expected index
set, consistent counts and successful child completion; full-path pairing
also requires every role and no fallback. Security transitions are counted
only for the 24 short examples. The single long pair and its individual
outcomes must remain in the private report, including equality indicators.

These modules are calculation components, not independent evidence of input
authenticity. Their caller must separately authenticate retained files,
terminal and resource proofs, the strict parser and current provenance before
and after recount. A separate independent recount is still required before
publishing any permitted aggregate. This review did not run the selected model
or independently inspect the current VPS stage.
