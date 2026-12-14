---
schema: fdtasks-spec/v3
id: FDEC-327
title: "Verify a stock Q4_K_M CPU GGUF transport within the FDUpdate limit"
type: Task
area: ai
component: stock-model-packaging
epic_id: FDEC-EPIC-D011
size: medium
initial_priority: P2
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-14T12:49:40Z
created_by: codex
atomicity:
  outcomes: ["Produce one reproducible stock CPU GGUF transport that fits the FDUpdate model candidate slot."]
  packets: ["Assemble and verify the deterministic stock Q4_K_M model tar.xz and its local CPU load."]
  independent_acceptance: false
  boundary_reason: "The executable recipe, archive integrity, transport size and native load verify one candidate."
---

# FDEC-327 stock Q4_K_M CPU transport

Start from ccb5c10767293d19427c4980d010466602d89f1c and the FDEC-324 frozen provenance and exact stock input identities. Verify the pinned eight-file Qwen/Qwen3-0.6B snapshot, card, Apache-2.0 license, converter and CPU toolchain. Build one independent technical alternative with standard Q4_K_M, local Linux x86_64 CPU quantization and deterministic tar.xz. Preserve FDEC-324, FDEC-093 and existing dependencies. The accepted FDEC-325 inactive publisher identifies the slot and 536870912-byte ceiling. Its published closure and the FDEC-324 checkpoint are source inputs.

Limit changes to scripts/package/stock-model-q4.sh and this task's evidence, events and first closure request, with one D011 membership event. Use separate private owned scratch and output paths. The artifact remains local. Admission, classifier quality, training, real email, external transfer, signing, release, rights clearance and activation are outside scope. Keep D011 Active and preserve all existing gates.

| AC ID | Scenario and trusted local steps | Environment and expected result |
| --- | --- | --- |
| AC-01 | Run bash scripts/package/stock-model-q4.sh twice with exact locally pinned inputs and independent output directories. Compare byte identity and SHA-256. Extract with tar -xJf and run sha256sum --strict -c SHA256SUMS. Repeat with a corrupt upstream card or license and check rejection prior to conversion. Exercise the size guard with over-cap compressed output and confirm rejected and occupied runs preserve existing output. | Ubuntu 24.04 x86_64 CPU in WSL using pinned CPU llama.cpp and the wheel-locked Windows Python converter. Archive is fdemailclassifier-model-linux-x86_64.tar.xz at most 536870912 bytes and includes the stock notices, exact provenance and strict checksums. |
| AC-02 | Run pinned native llama-completion under unshare --net with an extracted GGUF, prompt '2 + 2 =', two tokens, context 128, seed 42, temperature zero and GPU layers zero. Inspect verbose loader metadata. | Offline Linux x86_64 CPU. GGUF V3 and Qwen3 standard Q4_K_M load and complete a fixed invented diagnostic successfully. |

Record command identities, results, candidate size and digests, limitations and cleanup. Retain the checked candidate and its adjacent checksum in private local storage.
