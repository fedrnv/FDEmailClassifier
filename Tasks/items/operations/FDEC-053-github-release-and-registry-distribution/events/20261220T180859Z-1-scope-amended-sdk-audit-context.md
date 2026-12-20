---
schema: fdtasks-event/v3
event_id: 25c0dedf-1922-4825-b95f-5019324698d8
task_id: FDEC-053
event_type: scope-amended
created_at: 2026-12-20T18:08:59Z
actor: codex
owner: codex
base_revision: "16d9c50b850b250af1bb5fc284ba0e3737a9d747"
server_revision: null
task_sha256: 772c8b4e0a4a5cb6987a2b8112e9b800e7856a1f8ff85f046452d35edd351e61
policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
repository_rules_sha256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
readiness_file: evidence/linux-sdk-audit-context-readiness-v1.json
readiness_sha256: 91ae54e44c65d79e6300f0560a781d05383f7e13a300ab4d2aea2976dc2f3d83
---

Admit edits to scripts/package/rust-sdk.sh solely to add the four exact tracked source audit records and clarify their scope in the generated archive README.

- docs/api/dependency-audit-fdec036-v1.md
- docs/api/dependency-audit-fdec328-v1.md
- docs/api/dependency-inventory.json
- docs/legal/cargo-supply-chain-review.md

Keep all previous archived bytes, notice directory names and published audit records. The package recipe remains strict about required inputs. Use exact pinned producer recipes for historical receipts.
