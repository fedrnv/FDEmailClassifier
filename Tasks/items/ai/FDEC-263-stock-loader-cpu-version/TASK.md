---
schema: fdtasks-spec/v3
id: FDEC-263
title: "Accept the pinned CPU PyTorch build in the stock loader"
type: Bug
area: ai
component: stock-model-loader
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-262]
created_at: 2026-12-05T02:22:11.602Z
created_by: codex
atomicity:
  outcomes: ["Load the pinned stock model with the exact supported CPU PyTorch build while retaining truthful runtime identity and version checks."]
  packets: ["Correct CPU distribution version recognition and runtime identity, and verify accepted and rejected versions and actual CPU loading."]
  independent_acceptance: false
  boundary_reason: "Accepting the CPU build without preserving exact runtime identity would make resulting execution evidence misleading."
---

# FDEC-263 - Accept the pinned CPU PyTorch build in the stock loader

## Goal and scope

FDEC-262 found that the stock Qwen loader requires the literal distribution
version `2.15.0` and rejects the installed `2.15.0+cpu` wheel even though it is
the exact pinned upstream version. Accept the exact `+cpu` variant only for
PyTorch while retaining the previously accepted exact version and requiring all
other package pins. Check that the CPU-labelled package reports no CUDA or HIP
build; reject unrelated versions and local suffixes. Record the actual runtime
distribution versions, not an assumed version, in the loader identity.

Verify the actual pinned public stock snapshot and supported CPU wheel locally on
synthetic input. Keep snapshot verification, offline-only loading, CPU device,
privacy, consent, model admission and release boundaries unchanged. No real mail,
trained model, historical dataset, CUDA execution or publication of weights.

Allowed implementation paths: `training/baseline/`, and this task's append-only
records and first-closure version request.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Pinned CPU and original distribution versions | Focused version and loader identity tests including actual installed CPU wheel. | The exact original pin and exact +cpu build are accepted and actual versions are recorded. |
| AC-02 | Unsupported variants and mismatched dependencies | Focused tests for version suffixes, other versions and falsely CPU-labelled GPU builds. | Reject before model loading without weakening other package pins. |
| AC-03 | Actual stock loader | Load verified pinned public stock snapshot offline on CPU and inspect model and identity using synthetic input. | Actual CPU load succeeds, files remain verified, and no private data or trained model is used. |
