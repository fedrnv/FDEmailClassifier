# Draft decision brief: FDFiles private classification trial

Prepared 2026-12-04T11:23:19Z. Status: **draft evidence synthesis, no admission or release decision**. The project owner requested testing the classifier in FDFiles; this request sets the intended purpose but does not itself establish a third-party license, consent, current review or technical readiness. This brief contains no email, keys, passwords, model weights, record identifiers or private source documents. It is not a substitute for the underlying signed records or an independent legal assessment.

## Exact candidate and successful checks

- Evaluated package manifest SHA-256 `c5c9711c7c0e2fb8155ca8337cccf50c16de0e2300179540e1af407c8f024689`; selected description SHA-256 `5406ce2eac1606d55371e0429e8fc820062c2887deb7c0456d7c1de5448c1249`. Keep this candidate distinct from the original FDEC-087 historical return; authenticated metadata is not authority to substitute one artifact for another.
- The package's 39 payload files were authenticated in the recorded CPU review, and the original signed manifest and description were accepted by the Rust authentication path. This establishes recorded integrity/authenticity checks, not current permission or real inference.
- The owner entered the authority recovery password in a pinned-host interactive VPS session; the FDEC-215 and FDEC-223 handoff receipt HMACs passed. The protected result is not a separately signed independent attestation.
- Source-only checks for three historical source identities and two purposes passed on the 2026-12-01 checkout. Historical and current Gemma source audit bindings differ, and these checks do not prove consent, the complete historical split replay, or weight redistribution rights.

## Evidence gaps requiring an actual decision, not invented documents

1. Historical consent revisions 1?10 and available review anchors were authenticated, but the selected fits' historical review anchors do not equal the supplied current ones; 150 shared selected test identities were absent from revision 10. Absence does not itself prove revocation. Available recorded review expiry is 2026-12-05 20:44:07 UTC. Do not equate any historical HMAC, source audit or user request with a current exact-input decision. The owner reported no newer applicable originals; a separately qualified lawful path may be considered under the actual project contract, with explicit rationale and current status.
2. Training-source lineage of the two specialist heads is supported by historical source/report bindings; later specialist calibration inputs are not fully traced. Weight redistribution approval is not present. Distinguish private trial rights from public artifact redistribution.
3. An independent agent reviewed technical evidence and verifier code. That review did not establish the identity or competence of historical human reviewers, determine legal rights, perform a cryptographic audit, or make an operational admission decision.
4. Runtime issuance is not implemented: a future authorized operator must configure a separately trusted issuer, installation and exact model snapshot identity, protected current status and anti-rollback revision, reliable clock and validity limits, evidence review, and revalidation before result publication. A successful `verify_private_use` check alone does not grant rights or create an admitted bundle. The selected model, Python SDK and FDFiles bridge are not yet qualified end to end on actual messages.

## Observed quality and trial design constraints

On the recorded distinct 1,653-message held-out cohort, topic micro-F1 was 0.8763 and macro-F1 was 0.2134. The action head was correct on 316/619 labels versus 428/619 for an always-archive baseline. The spam head flagged 0/6 reviewed positives and the phishing head 0/5; both abstained on all 11 positives. Malware had no reviewed positives and no decisions. These aggregate results do not prove safe operation or generalize automatically to the FDFiles mailbox population.

Until separately qualified, present suggestions only for human review, preserve message location and original content, and do not represent the classifier as spam, phishing or malware protection. Exact technical enforcement, privacy controls, operational rollback, data retention and acceptance thresholds must be implemented and checked before any real-message trial. This document does not issue instructions to activate or move messages.

## Bound source identities

- `Tasks/items/ai/FDEC-087-apple-silicon-mlx-training-handoff/evidence/selected-handoff-receipts-auth-v1.md`: SHA-256 `a3569437f44366c4e21e52e70c9c064f5aa0e6273e9ed27eccde1bb78d4b8609` (LF-normalized text identity).
- `Tasks/items/ai/FDEC-087-apple-silicon-mlx-training-handoff/evidence/rust-evaluated-manifest-auth-v1.md`: SHA-256 `d17f520bd5a0786d629d287bf2f3b542ca0c9936b93866f4877a60e93bca4c2e` (LF-normalized text identity).
- `Tasks/items/ai/FDEC-087-apple-silicon-mlx-training-handoff/evidence/selected-provider-source-rights-recheck-v1.md`: SHA-256 `299a993e4af1ee39599099adf09fd22135c5280271edfe189884b40d38943e27` (LF-normalized text identity).
- `Tasks/items/ai/FDEC-087-apple-silicon-mlx-training-handoff/evidence/authority-lineage-2026-12-01.md`: SHA-256 `c10477e00079270279024f7cdf3befce43ca92e57e0aa95992996bd0cce76b2e` (LF-normalized text identity).
- `Tasks/items/ai/FDEC-087-apple-silicon-mlx-training-handoff/evidence/selected-provider-current-review-boundary-v1.md`: SHA-256 `4deb22f7f22a274789c24b1ba3c2a1cc5c6ff4869341f7208bfe9976898f25c9` (LF-normalized text identity).
- `Tasks/items/ai/FDEC-087-apple-silicon-mlx-training-handoff/evidence/selected-review-evidence-recovered-v1.md`: SHA-256 `4834c442614029e8342f17680c5da984ffa547fc0dc3a5042b10b887c68af388` (LF-normalized text identity).
- `Tasks/items/ai/FDEC-087-apple-silicon-mlx-training-handoff/evidence/selected-specialist-train-source-lineage-v1.md`: SHA-256 `7a5b1bdea0792f28f675345ada327fddbcbd9fe10c2abc64f92d19b654784dcd` (LF-normalized text identity).
- `Tasks/items/ai/FDEC-087-apple-silicon-mlx-training-handoff/evidence/mac-training-and-held-out-quality-2026-11-27.md`: SHA-256 `3a52c696c25e6d269c5c5c82e9f2b8694234c0e0cd5761b96c16ecf38dc167d7` (LF-normalized text identity).

The repository also contains `Tasks/items/foundation/FDEC-025-model-registry-and-hot-reload/evidence/synthetic-use-verifier-v1.md` in the published synthetic verifier candidate at `0784d69c47ab47fad6a9dc3f15a0e5a667728bed`. Its tests and independent review cover only synthetic signed records. The FDEC-258 task remains blocked on a separate rejected cleanup operation.
