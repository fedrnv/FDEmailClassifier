---
schema: fdtasks-spec/v3
id: FDEC-306
title: "Prepare an internally signed Q5 shared candidate"
type: Task
area: ai
component: q5-signed-candidate
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-288, FDEC-293, FDEC-295]
created_at: 2026-12-06T20:42:20.879Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Accept an exact separately authorized Q5_K_M derivative as an internal shared candidate without weakening existing guards."]
  packets: ["Extend signed lineage format handling and verify all profiles, altered grants, exact file identity and default guard denial."]
  independent_acceptance: false
  boundary_reason: "The new format is safe to prepare only with the existing signed provenance and unchanged guard boundaries."
---

# FDEC-306 - Internal Q5 signed candidate

## Goal and scope

The owner prioritizes model optimization before FDFiles integration and excludes
pruning and CUDA. FDEC-295 privately measured a selected Q5_K_M shared base
that was smaller than Q8, but used a test-only source overlay. Extend the
existing internal signed quantized lineage and preparation boundary to accept
exactly the canonical `Q5_K_M` label alongside the existing Q8 and Q4 labels.
Retain separate original and derivative signed uses, exact manifest, base,
adapter digest and size binding, all seven nonempty profiles, snapshot quotas,
recheck and invalidation semantics. The label is an authenticated claim, not
inspection proof of actual GGUF tensor types. This change must not create a new
trust root, private tuple, implicit native guard, result binding, public API,
quality approval, real-mail authority or model distribution. Existing defaults,
F16/Q8/Q4 behavior, fail-closed guard denial and legacy identity protection stay
unchanged.

Use synthetic signed records and files only for new tests. Exercise all profile
subsets, quota release, original and derivative scope and status changes,
format relabelling without a newly signed derivative grant, malformed/unknown
format, altered identities, and native default denial. Run Linux CPU focused
signed-preparation and shared-runtime compatibility checks, no synthetic-feature
normal build, format/static checks and independent engineering review. If the
available technical Q5 fixture has no Q5_K tensors, describe that limitation;
do not present it as Q5_K native-kernel qualification. Existing FDEC-295
selected-model evidence remains diagnostic and does not establish accuracy,
safety, rights, production admission or capacity. No real mail, trained-model
inference, training, pruning, CUDA, FDFiles work or release.

Allowed paths: `crates/core/src/models/selected`, this task's scripts, evidence
and events, and its first closure version request. Preserve accepted history,
other work, and all private weights, hashes, messages and credentials.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Signed Q5 candidate | Synthetic signed lineage/profile and snapshot tests | Canonical Q5_K_M is bound to independently signed exact source and derivative, all seven role profiles and quotas. |
| AC-02 | Changed scope and guard | Mutated format, identity, signature, status and default-deny tests | Stale or forged scope fails closed; accepting a label grants no native role or real-mail authority. |
| AC-03 | Compatibility | Existing Q8/Q4/F16 focused checks, Linux native and normal builds, independent review | Existing behavior and public boundaries remain unchanged; fixture and prior model-quality limitations are explicit. |
