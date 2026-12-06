---
schema: fdtasks-spec/v3
id: FDEC-307
title: "Verify native Q5_K execution on a synthetic model"
type: Task
area: ai
component: synthetic-q5-k-native
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-292, FDEC-295, FDEC-306]
created_at: 2026-12-06T21:05:52.946Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Verify the internal Q5 shared route with real Q5_K tensors on a random synthetic CPU model."]
  packets: ["Build and inspect a random Q5_K technical fixture and verify guarded native roles, numerical observations and ownership against its synthetic source."]
  independent_acceptance: false
  boundary_reason: "A Q5 native execution claim requires both inspected Q5_K tensors and guarded native execution on the same fixture."
---

# FDEC-307 - Synthetic native Q5_K execution

## Goal and scope

The owner prioritizes model optimization before FDFiles integration and excludes
pruning and CUDA. FDEC-306 supports a separately signed Q5_K_M candidate but its
small random fixture fell back to other tensor types. Create a separate synthetic
wide F16 GGUF by deterministically expanding only the public random F16 fixture,
then use the pinned CPU quantizer to produce a Q5_K_M derivative without training,
importance data, real mail or historical inputs. Inspect both models with a
pinned GGUF reader: bind architecture, tokenizer, tensor names and shapes, record
actual tensor types and require at least one Q5_K tensor. Preserve original random
source and no-overwrite private artifacts. If this cannot be produced safely,
retain exact failure evidence and do not claim Q5_K execution.

On the authorized Linux CPU VPS, exercise the actual shared native route with
synthetic LoRA adapters, signed synthetic original and derivative records, and a
separate exact technical-only guard list. Require a normal default build to deny
the Q5 tuple; in the qualified test build exercise both general roles and the
unadapted security role, actual native decode/feature extraction, finite repeated
results, cancellation and ownership cleanup. Compare numerical feature outputs
with the matching random F16 source and report observed differences without
assuming accuracy or a tolerance justified by real data. Inspect whether native
execution uses the Q5_K tensors; do not infer a production performance or model
quality guarantee. Verify fixture, source and guards before and after each run;
no stub, partial success or silent missing role. Technical guard lists and
instrumentation remain test-only and must not enter the normal library.

Use CPU, bounded memory and runtime, zero swap, private network, restricted
sockets, no core dumps and no more than two CPU quotas. Keep random model files
and detailed streams private. Preserve FDEC-295 and FDEC-306 evidence and all
user data. No trained weights, private model identity, real or historical mail,
model distribution, production grant, FDFiles integration, release or change
of security thresholds. Prior Q5/Q8 security concerns remain unresolved.

Allowed paths: `crates/core/src/models/selected/tests`, this task's scripts,
evidence and events, and its first closure version request. Production source
and accepted task records remain unchanged. Review the test and safety boundary
independently.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Actual synthetic Q5_K | Pinned generation, quantization and GGUF inspection | Random source and derivative identities, shape/tokenizer preservation and actual Q5_K tensor presence are verified, or a bounded failure is recorded. |
| AC-02 | Guarded Q5 native route | Default-deny and technical-only qualified CPU checks | All three roles execute the intended boundaries, native work and teardown with no implicit production qualification. |
| AC-03 | Comparison and review | Compare F16/Q5 feature observations and independently review | Finite outputs, observed drift, resource limits and limitations are accounted for without quality or rights claims. |
