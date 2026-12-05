---
schema: fdtasks-spec/v3
id: FDEC-279
title: "Support exact private tokenizer-guard qualifications"
type: Task
area: ai
component: private-quantized-guard
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-267, FDEC-274, FDEC-278]
created_at: 2026-12-05T21:13:04.796Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Enable a separately built private runtime to apply the existing tokenizer guard to exact operator-qualified model identities and roles."]
  packets: ["Bind a validated private build-time identity list to unchanged sealed-model and tokenizer guard behavior, verify default denial and exercise private quantized candidates."]
  independent_acceptance: false
  boundary_reason: "The private identity binding, fail-closed defaults and tokenizer guard checks must be verified together before any derivative can be exercised."
---

# FDEC-279 - Private quantized tokenizer guard qualifications

## Goal and scope

The owner prioritizes non-pruning model optimization before integration. The
original runtime deliberately qualifies only exact original model digests for
the native untrusted-span guard; FDEC-267 found all six private Q8/Q4 derivatives
retain their originals' tokenizer metadata and model structure. Add a strictly
opt-in, build-time private set of exact digest and purpose pairs for a separate
runtime artifact. The normal artifact without private input must retain exactly
its existing behavior, and no runtime-supplied or signed manifest identity may
implicitly expand guard qualification. The existing immutable snapshot identity,
role checks and native tokenizer/span algorithm remain mandatory. New matches
must be explicit, bounded and validated; unknown identities, wrong roles,
malformed or missing requested private input and unsealed models fail closed.
Do not put private model hashes, the private list or the resulting binary in Git,
public packages, shared build caches or external logs; all-features builds with
no private input retain normal guard behavior.

Record the limited private-operation assessment and independent technical
review before testing. Verify the FDEC-267 identities and tokenizer comparison,
then test normal rejection and the separate private build against exact Q8/Q4
provider derivatives with authenticated prompt and wholly invented inputs, plus
negative marker/role checks. Execute on the owner-authorized VPS, with one
CPU-only process at a time, root-private artifacts, bounded resources, private
network and no swap. No model admission, actual or historical email, private
weights or output publication, training, pruning, CUDA, deployment, release or
FDFiles integration. Model quality and security-head accuracy remain separate.

Allowed paths: `crates/core/Cargo.toml`, `crates/core/build.rs`,
`crates/core/src/inference/`, `bindings/python/Cargo.toml`, `bindings/python/README.md`,
and this task's scripts, evidence and events and its first closure version request.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Default and private build configuration | Parser tests and baseline/private builds, including missing or malformed explicit input | Default known identities unchanged; private compile input is strict, bounded and embedded only in the separate private artifact. |
| AC-02 | Identity, role and input boundary | Unit and native tests for unknown/wrong roles, unsealed identities, token markers and normal rejection | Exact private digest/purpose is required and unchanged native span guard still fails closed. |
| AC-03 | Private quantized execution | Verify protected source and tokenizer evidence; test Q8/Q4 provider through both runtimes on artificial inputs; rehash files | Only the private build can exercise exact checked derivatives, outcomes and limitations recorded without production-use claims. |
