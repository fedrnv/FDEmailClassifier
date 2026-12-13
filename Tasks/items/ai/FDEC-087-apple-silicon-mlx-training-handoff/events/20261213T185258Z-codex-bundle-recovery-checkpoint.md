---
schema: fdtasks-event/v3
event_id: 11afec23-603b-4aa5-a5de-cb2045b0064d
task_id: FDEC-087
event_type: status-changed
created_at: 2026-12-13T18:52:58Z
actor: codex
owner: codex
base_revision: "537f009581a5203fe96784425649f9855eff8b21"
server_revision: null
task_sha256: "ef5a8045cde6b16fb179b748b2138bbdb6c13649e5dc059ba406ffe01ffe1b06"
policy_sha256: "195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a"
---

Blocked -> Blocked. Recovered the identity of the pack represented by the
damaged bundle's saved trailer. An in-memory comparison reconstructed the
exact previously indexed readable bundle. That index excludes both required
calibration commits. See
[evidence/calibration-source-bundle-recovery-v1.md](../evidence/calibration-source-bundle-recovery-v1.md),
SHA-256 25b5dc2417d7e8357386fcf9271252dce2ef4b4d7a461cd6db56972451497340.
Both originals were preserved.

Manual FDTasks 5.13 revalidation at the published base found the
Codex-owned Blocked checkpoint at 643a1138e60791947aa505b92a9d1ab263aa38bb,
D003 Active, and the amended dependencies FDEC-019 and FDEC-101 Done at
6426492fe6ead5c4c4070a58705a3d74cdb2bd26 and
a8f98af800d07c12b33cba1315897f3877494c3b respectively. The
read-only comparison was within the existing task scope.

| Applicable source | SHA-256 |
| --- | --- |
| REPOSITORY_RULES.md | d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8 |
| Tasks/FDTasks_5_13_ADOPTION.md | c2c4fc24f2abd06069ad21b6f1ed39d7bf4f9842a5f9cf6a7417cfaca7ca2a23 |
| AGENTS.md | e9100dd7b91516bbdbce8e92ccb0aede6cf4708116d4c93d204c3de92d6af2ad |
| DEVELOPMENT.md | fd3785b8935b68ca32605ea3500bf58b25ae74fe3e60813f388b56416edd91b0 |
| Tasks/AGENTS.md | 8271be3e5375638b08e36f2ded22be13352e309e3926d37f92157ad0330d7f91 |
| Tasks/dependency-amendments/FDEC-087-D001.json | aa16d4965b0a72b0ae6a84a8add38864de85db281635b51b1dceb4cb16dad79d |

Resume when the exact calibration lineage can be authenticated and current
signed authority and independent review for the exact historical return
inputs are available for the existing admission checks. FDEC-020 remains
gated on FDEC-087. Model admission and actual private-data processing require
their own current verification and authority.
