---
schema: fdtasks-spec/v3
id: FDEC-308
title: "Bind a quantized shared candidate to its execution identity"
type: Task
area: ai
component: quantized-execution-identity
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-288, FDEC-293, FDEC-306, FDEC-307]
created_at: 2026-12-06T21:57:10.924Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Produce and recheck a distinct internal identity for an exact quantized shared candidate."]
  packets: ["Construct an opaque derivative identity from retained snapshots and both signed uses, with fresh fail-closed matching and focused boundary tests."]
  independent_acceptance: false
  boundary_reason: "A derivative identity is useful only when its retained files, signed scopes and recheck cannot be separated."
---

# FDEC-308 - Internal quantized execution identity

## Goal and scope

The owner prioritizes model optimization before FDFiles integration and excludes
pruning and CUDA. The shared Q5/Q8 worker cannot safely reuse the legacy selected
result binding: it describes the original model and omits the derivative. Add a
separate opaque crate-private identity, constructible only from a successfully
rechecked quantized candidate and its actual retained sealed snapshots. It must
bind the original authenticated execution identity, original base digest and
size, exact signed lineage record digest, derivative digest and size, canonical
quantization format, both fixed-role adapter identities and sizes, selected
nonempty role profile, original and derivative signed grant identities and
relevant evidence. Check actual retained base and selected adapters against the
bound identities, and adapter presence against the profile; unselected adapter
identities remain signed but are not claimed to be loaded. A foreign process,
failed recheck, changed file identity or mismatched identity fails closed.

Provide a crate-private comparison operation that first rechecks both signed
uses and the exact retained candidate, then compares this opaque identity; a
mismatch invalidates the checked candidate. Valid current status may advance;
identity equality alone must never establish freshness or authority. The host
still owns issuer trust, clock, status antirollback, input permission, lease,
cancellation and atomic publication. Do not expose hashes, paths or model
handles, create public constructors, convert to the legacy binding, attach a
new receipt or claim that a worker result is bound. Adaptive context, KV/cache,
CPU settings and output receipt are distinct execution/publication boundaries
for later tasks; this identity is not evidence that a specific configuration ran.
No model admission, real mail, trained weights, rights decision, threshold change,
distribution, FDFiles work or release.

Use synthetic signed records and files only. Verify Q8/Q4/Q5 and all seven role
profiles, changed lineage/base/size/format/adapter/grants/evidence/profile,
relabelled records, both revocations, invalid signatures, status mismatch, PID
and fork, retained snapshot and quota behavior, and original compatibility.
Run focused Linux CPU tests and a normal non-synthetic build, plus independent
engineering review. No pruning, CUDA or hosted acceptance tests.

Allowed paths: `crates/core/src/models/selected`, this task's scripts, evidence
and events and its first closure version request. Preserve accepted history and
all private weights, messages, hashes and credentials.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Exact derivative identity | Synthetic signed preparation, all formats and profiles, retained snapshot checks | Opaque identity covers the exact original/derivative and actual loaded roles without exposing legacy binding. |
| AC-02 | Recheck and isolation | Changed identity, grant, status, revocation and fork tests | Mismatches or invalid current observations fail closed, while fresh valid status can advance. |
| AC-03 | Compatibility and review | Original candidate tests, normal non-synthetic build and independent review | Existing public APIs and F16/Q8/Q4/Q5 behavior remain unchanged; no production rights or result binding is claimed. |
