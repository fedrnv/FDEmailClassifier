---
schema: fdec-independent-registry-applicability-review/v1
task_id: FDEC-348
created_at: 2026-12-22T16:42:43Z
reviewer: codex-fde-goal-coordinator
result: Accepted
source_sha: dda337417f099bb0a6f27483066f233164de6e9a
source_tree: 6465b8579341a77b9b4ff0e2308ae8df7396615a
assessment_sha256: c0f1a356ae6bf94f3d0b254922776aa4f585079b4c6a0d3d4b5a821417111b92
check_sha256: b521ee0a32bbf54dd33148c7f3e0d69b9f14d1013faf91a446e5bc30b3319001
---

# FDEC-348 independent applicability review

The goal coordinator reviewed the published claim and exact assessment
and check records independently of the executor and their authorship.
The coordinator rechecked the public release and tag, the five asset
hashes from its independent anonymous streamed readback, the GitHub
issuance exclusions, the signed plan's null registry targets, the tagged
Cargo and Python manifests and Dockerfile, and Accepted D007 and D008
results.

**AC-01 Accepted.** Crates.io, PyPI and GHCR are each inapplicable to the
exact approved Linux SDK distribution v0.1.0.0. The evidence records the
exact positive decision for reviewing each destination's applicability.
No registry coordinates or registry issuance are claimed. FDEC-344,
FDEC-346 and the later D010/D013 delivery requirements retain their
accepted scope.

**AC-02 Accepted.** For each destination the actual approved plan digest
rejected the modified candidate. A local re-pin of the synthetic plan
still failed the complete signed inventory check. The checked output
and attached result prove rejection of all three variants. The reviewed
signed positive used the exact approved inventory. The review found no
blocking issue.
