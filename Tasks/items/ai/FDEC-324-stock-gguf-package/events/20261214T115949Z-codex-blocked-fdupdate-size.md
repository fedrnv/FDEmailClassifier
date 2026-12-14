---
schema: fdtasks-event/v3
event_id: 08372011-3360-4e1b-9f6c-8624e570c8c9
task_id: FDEC-324
event_type: status-changed
created_at: 2026-12-14T11:59:49Z
actor: codex
owner: codex
base_revision: 747cfd4f0a53b07bae3a6153b09cf366db065692
server_revision: null
task_sha256: 56c2e231391fc27ae66431bb95b5314bb3184daf2147233f881cab35b857afbd
policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
evidence_file: evidence/stock-package-cap-blocker-v1.md
evidence_sha256: 72d5ff0b707b788391791955c75fb9d202dec7da550f7eeeb0149d93469912c2
---

InProgress -> Blocked. The exact stock Qwen3 Q5_K_M GGUF was built and loaded
on the pinned Linux CPU runtime. The deterministic XZ technical archive is
543424688 bytes, exceeding the 536870912-byte FDUpdate cap by 6553776 bytes.
The stock Q5_K_M criterion is retained. Resume if an eligible lossless package
of these exact GGUF bytes fits the FDUpdate envelope and passes the existing
focused checks. No closure or version request.
