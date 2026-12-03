# Selected-provider handoff receipt authentication

On 2026-12-03 the owner entered the separately held archive password directly
into a protected interactive session on the previously authorized Linux VPS.
The host's ED25519 fingerprint had been checked against the pinned known-hosts
entry. The verifier decrypted the two authority files in process memory, used
them to check their own handoff manifests and receipts, and did not write the
password, decrypted archive or keys. The recovery directory and the resulting
record were root-owned, mode 0700 and 0600 respectively.

The exact private verifier SHA-256 was
`263a1a56e7b9ac71986576a2b19406867240f8f042fd60935cf673f97cbd978d`.
It checked the encrypted container against SHA-256
`d21d2dcd40426816109cef3514e43450e78a76ebbce9284148d703383e1eff7a`
and the previously received training-evidence ZIP against SHA-256
`d35fc0a427a9198c6398d884fd8fd01f015185fefb28122489af67a201978a3c`.
The verifier checked each 32-byte key against the corresponding manifest's
authority digest, recomputed the canonical manifest digest and the
`fdec-mlx-handoff/v1` HMAC, and compared both with its receipt. Both
FDEC-215 `833_step650` and FDEC-223 `1234_step960` passed. A prior synthetic
check also verified a valid fixture and rejected an altered receipt.

The root-protected result record has SHA-256
`6a68fcf2d39b3726d1606ddb3f35ae69d3dd4c9bdf1d4b24eaf7ef1ee7065c1c`.
It is a local verification result, not a separately signed attestation. This
resolves the previously unverified selected-provider handoff-receipt HMACs
recorded in `selected-provider-training-evidence-v1.md`; it does not prove a
physical device transition, current consent, model-use rights, quality or
admission. No real message, trained-model inference, key or password was
printed or committed. No release, FDFiles activation or task closure follows.
