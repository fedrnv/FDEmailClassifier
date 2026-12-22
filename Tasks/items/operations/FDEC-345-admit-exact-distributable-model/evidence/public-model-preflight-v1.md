# FDEC-345 public model admission preflight

On 2026-12-22, a read-only preflight used authoritative FDEmailClassifier
main `47232687ca6d0e99a0e3762b100056e10adca921` (tree
`b54262b74aa0070e6dab4d7c1ac8d4554f413568`). The FDEC-345 definition
SHA-256 is `ec897c2739cdd9457a5f38ba85f58a954c1aa27d79398e296fb88dcd4d237298`,
FDTasks 5.13 policy SHA-256 is
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`, and
repository rules SHA-256 is
`d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`.
FDEC-345 remains Planned. AC-01 remains open.

## Existing package evidence

D011 R001 and FDEC-324/FDEC-327 record two locally built stock
Qwen/Qwen3-0.6B CPU archives from publisher revision
`c1899de289a04d12100db370d81485cdf75e47ca`. The technical review records
the publisher's Apache-2.0 license and model card, provenance, conversion
and quantization notices. The FDUpdate per-artifact ceiling is 536,870,912
bytes. The FDUpdate release schema at `4c3169a607b72b4bb0b6e07ae789c4188c74234c`
retains that ceiling. Deployed limits may also apply.

| Candidate | Bytes observed locally | Historical archive SHA-256 | Bytes below ceiling |
| --- | ---: | --- | ---: |
| Q4_K_M `fdemailclassifier-model-linux-x86_64.tar.xz` | 473,668,104 | `190ec259de8258b7b0a5e67bca217ba40675ae0e2e48a31a7f0cbe8600ef89df` | 63,202,808 |
| Q5_K_M `stock-qwen3-0.6b-q5_k_m.tar.xz` | 534,023,348 | `9801b867ecf1a3e11672908c3323b0674ec83c0fe094373ac8e77124d7d6cebb` | 2,847,564 |

A bounded `stat -c '%n %s %F'` on the two published retention paths through
WSL Ubuntu 24.04 returned exit zero and reported a regular file at each
expected length. WSL printed a nested-virtualization warning before the
successful terminal response. The table uses current lengths and D011's
previously verified SHA-256 values. The preflight used file metadata only,
so current content digests and contents remain unverified.

FDEC-327 verified Q4_K_M as a standard tar/XZ archive and loaded the
extracted GGUF V3 with a pinned Linux x64 llama.cpp CPU build and an invented
prompt. The Q5_K_M archive requires the repository's FDL1 reconstruction
step before loading the documented GGUF V3. The technical load receipts cover
those package formats and that CPU toolchain. Compatibility with the
intended current FDE host package and admission contract remains unverified.
The D015 learned Inbox topic model has separate private-use scope and
provenance. Its approval supplies no public redistribution decision.

The original 543,424,688-byte technical stock archive with SHA-256
`d9d6b0f0ab8942c5c8dffdabcc58c8738b59e75bfb8305c715f11f3e474e296e`
remains ineligible by 6,553,776 bytes. That documented rejection and the
D011 ceiling-plus-one fixture are prior negative evidence relevant to AC-02.

## Authority and restart

D007 closure evidence SHA-256 is
`a6aaaa62f8ce086aee8b824ba4132f1ab4f6b947db8e369ce4fb6810f5c8b4cb`.
D008 closure evidence SHA-256 is
`34c71a45514f0b33a1affa8d463c440377e2138c81f4e7632a4d3d9fda2175ee`.
FDEC-057 accepted local source `03fac957e18c6a25af4d00f636ba68a5eb676939`.
D008 R001 result SHA-256 is
`70e002bc60a716f0505cff9b7cad541e2a7f554b890a648fa43d59343bb325f0`.
That review's synthetic model staging verifies the control boundary.
FDEC-342 approves the sequence from local acceptance to operational work.
The published FDEC-343 exception covers SDK 0.1.0 at
`fdemailclassifier/sdk/linux/x86_64`, and the committed FDUpdate manifest
has target `sdk` and `model: null`.

The published records reviewed contain no operator selection of these
exact archives for FDEC-345 and no distinct exact-artifact admission and
redistribution decisions for one of them. The trained classifier weight
release audit list is empty. Restart after the operator identifies an
already lawful package by digest and permits focused verification in an
approved local environment. Revalidate exact source and current governing
rules. Measure the permitted package and verify its current digest,
provenance, eligible notices, public and commercial-use terms, size, format
and compatibility for the intended FDUpdate destination through the existing
controls. AC-01 requires independently evidenced admission and redistribution
decisions that bind the same bytes. An unavailable or mismatched package,
uncertain rights or failed compatibility keeps the task open. The subsequent
FDEC-346 issuance requires its own approved model target, signed release
inputs and authorization.

This preflight wrote no package or external operational state. It used
published records and the two metadata reads and produced no temporary model
files.

- [D011 independent review](../../../../epics/FDEC-EPIC-D011/reviews/R001/RESULT.md)
- [FDEC-324 size rejection](../../../ai/FDEC-324-stock-gguf-package/evidence/stock-package-cap-blocker-v1.md)
- [FDEC-327 Q4 verification](../../../ai/FDEC-327-stock-q4-transport/evidence/local-verification-v1.md)
- [FDEC-342 sequencing authority](../../../governance/FDEC-342-local-acceptance-release-sequencing/evidence/owner-authority-v1.json)
- [FDEC-343 SDK-specific decision](../../FDEC-343-authorize-exact-fdupdate-operating-path/events/20261222T070615Z-01-scope-amended-sdk-repository-access.md)
- [FDUpdate release schema](https://github.com/fedrnv/FDUpdate/blob/4c3169a607b72b4bb0b6e07ae789c4188c74234c/crates/fdupdate-contract/schemas/fdupdate-release-v1.schema.json)
