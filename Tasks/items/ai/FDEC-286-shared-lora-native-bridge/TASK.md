---
schema: fdtasks-spec/v3
id: FDEC-286
title: "Connect verified shared LoRA snapshots to the CPU backend"
type: Task
area: ai
component: shared-lora-native-bridge
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-284, FDEC-285]
created_at: 2026-12-06T03:10:02.565Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Open an internal shared-base native CPU group directly from a rechecked role-bound protected preparation."]
  packets: ["Connect the verified shared profile to native construction while enforcing process identity, protected leases, role and lifetime boundaries, and verify the complete bridge with synthetic signed fixtures."]
  independent_acceptance: false
  boundary_reason: "The bridge is safe and usable only when signed role selection, native construction, process guards and retained leases are verified together."
---

# FDEC-286 - Verified shared LoRA native bridge

## Goal and scope

The owner prioritizes model optimization before FDFiles integration, excluding
pruning and CUDA. Connect FDEC-285's verified shared preparation to FDEC-284's
internal Linux CPU shared-base constructor for any of the seven nonempty role
subsets. An open requires a fresh signed-use recheck from the exact retained
candidate and matching origin PID immediately at the native boundary. Construct
only from the exact sealed base and role-specific adapters with fixed scale 1.0;
never accept a caller-provided path, role remapping, unsealed data or arbitrary
digest. Recheck after potentially lengthy opening, reject cancellation and
unsupported devices, and destroy all partial native resources on failure.

Keep the original protected leases and registry reservations alive until native
contexts, adapters and base have closed; ensure process/fork safety and prevent
simultaneous use or a second native group from one mutably borrowed preparation.
A failed recheck must not leave the previous observation usable. Registry budget
covers protected snapshots, not total process RSS or native context allocations.
The returned group is crate-private and must expose no production inference
handles, paths, output, worker or new admission token. Adapted general guards
remain unqualified. Signed identity does not prove rights, quality or current
trusted clock/status; preserve the existing defaults and public APIs.

Exercise the actual bridge on Linux using synthetic signed documents, the random
technical GGUF and two nonzero technical adapters for all role subsets; verify
exact role ownership, native construction, repeated deterministic technical
features where appropriate, sealed lease/budget lifetime, invalid and revoked
inputs, cancellation, GPU rejection, fork and drop behavior. Test existing
shared binding and native paths for compatibility. No real mail or trained
weights, actual model admission, publication, service deployment, FDFiles work,
CUDA or pruning is authorized by this internal bridge task.

Allowed paths: `crates/core/src/models/selected`, `crates/core/src/inference`,
this task's scripts, evidence and events and its first closure version request.
Retain all unrelated work.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Verified inputs to actual native opening | Synthetic signed random-model fixtures for seven role subsets, wrong/revoked/expired observations and unsupported device/cancellation | Exactly the requested role contexts open from the bound files; failures expose no native group and do not weaken guards. |
| AC-02 | Lifetime, process and rollback | Sealed lease/budget ownership, partial failure, recheck, borrow and fork tests | Contexts close before leases, budget remains reserved to last owner, inherited native use is denied, and failures release resources. |
| AC-03 | Compatibility and evidence | Linux CPU feature build and focused existing shared/native binding checks; Windows default build | Prior non-shared paths stay unchanged; no public handle, worker, inference authority or real-mail quality claim is introduced. |
