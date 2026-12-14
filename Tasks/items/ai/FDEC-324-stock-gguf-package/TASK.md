---
schema: fdtasks-spec/v3
id: FDEC-324
title: "Assemble a local pinned stock Qwen3 CPU GGUF package"
type: Task
area: ai
component: stock-model-packaging
epic_id: FDEC-EPIC-D011
size: medium
initial_priority: P2
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-14T10:56:40Z
created_by: codex
atomicity:
  outcomes: ["Produce one reproducible local CPU GGUF package from the exact published stock Qwen3-0.6B snapshot."]
  packets: ["Verify snapshot and converter identities, convert and quantize on CPU, and verify the resulting local archive and native load."]
  independent_acceptance: false
  boundary_reason: "The identified GGUF, its assembly recipe and local integrity checks form one reproducible package contract."
---

# FDEC-324 stock Qwen3 CPU GGUF package

Use baseline 1e2f78a9559542234cc48d499b9cdde85233b023 and the exact Qwen/Qwen3-0.6B revision c1899de289a04d12100db370d81485cdf75e47ca. Verify all eight files of training/baseline/qwen-stock-v1.json by exact length and pinned digest. Verify the pinned publisher license and card and use only the upstream stock snapshot, with no training or adapters. Freeze the existing audited llama.cpp converter and tool dependencies. Target Q5_K_M using local Linux x86_64 CPU tooling.

Implementation paths are scripts/package/stock-model.sh and docs/models/stock-gguf-v1.md. Store weights and archives only within an ignored private local directory. Commit the reproducible recipe and public hash-bound metadata. A missing or misidentified input or over-limit result fails closed without replacing any verified output. Exclude real mail, generated or private training data, historical weights, credentials, hosted compute, service activation, product admission, independent rights clearance and external artifact upload. The package is for local evaluation and future admission review.

| AC ID | Scenario and trusted local steps | Environment and expected result |
| --- | --- | --- |
| AC-01 | Verify the exact eight-file publisher snapshot with the stock profile, run bash scripts/package/stock-model.sh twice from identical pinned inputs, compare archive and GGUF SHA256, and verify archived checksums after extraction. Reject a corrupted input before conversion. | Linux x86_64 CPU, isolated stock and tool directories. Same-byte outputs, Q5_K_M model, source and toolchain identities, Apache-2.0 text, attributable modification and notice information. Exact archive bytes at most 536870912. |
| AC-02 | Open the resulting GGUF with the pinned native llama.cpp CPU runtime in a separate local technical check. If authorized by the applicable boundary, run a fixed short diagnostic with invented technical input and record the exact invocation. | Linux x86_64 CPU, no mail or production runtime. Successful load and exact shape/quantization evidence. No model quality, signed admission, redistribution or FDUpdate publishing claim. |

Record the exact command, toolchain, expected and actual checks, model and archive hashes, and owned cleanup. Keep the local handoff package and proven reusable inputs. Preserve the existing D011 gate, rights and review requirements.
