---
schema: fdtasks-spec/v3
id: FDEC-289
title: "Open scoped quantized shared models in the internal CPU bridge"
type: Task
area: ai
component: quantized-native-bridge
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-284, FDEC-286, FDEC-287, FDEC-288]
created_at: 2026-12-06T04:41:41.020Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Open a provenance-bound quantized shared candidate in a separately guarded internal native CPU session."]
  packets: ["Connect exact sealed derivative and adapter leases to isolated role contexts with both authority rechecks, guard isolation, transactional cleanup and focused technical tests."]
  independent_acceptance: false
  boundary_reason: "Native construction and its scoped authority, role isolation and resource protections are one inseparable bridge contract."
---

# FDEC-289 - Quantized native bridge

## Goal and scope

The owner prioritizes model optimization before FDFiles integration and excludes
pruning and CUDA. FDEC-288 prepares but cannot open a derivative; FDEC-286
opens only the original shared base. Add a distinct internal bridge from the
exact FDEC-288 sealed derivative and selected adapters to CPU shared native
contexts. Recheck both exact signed-use inputs before and after native open,
enforce cancellation, PID, exclusive borrow, role identity, immutable lease
and transactional cleanup. A derived capability must not be constructible as
the original F16 input capability. Even if a build-time private digest table
claims a security guard, quantized bridge roles remain explicitly unqualified
for general and security guards. Preserve existing F16 behavior. Expose no
production model/role handles, generation, mail or admission.

Test all seven role profiles on a hash-verified randomly initialized technical
Q8 GGUF and two nonzero synthetic adapters, with adapter context isolation,
guard denial, budget and native lifetime, forged/mismatched/revoked authority,
cancellation before and during open, post-check cancellation, and fork.
Use CPU, no sockets, restricted resources, synthetic inputs only. Verify
technical fixture identity and recorded tensor inspection; the tiny fallback
Q4 candidate is not evidence of Q4_K_M tensor format. Build without synthetic
feature as well. Include independent engineering review. FDEC-287 diagnostic
does not establish model quality; Q4 differences remain unresolved. No real
mail, training, real model use, production use, publishing or FDFiles work.

Allowed paths: crates/core/src/inference, crates/core/src/models/selected, this
task's evidence/events and first closure version request. Preserve all unrelated
and accepted files.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Bound derivative native sessions | Linux Q8 synthetic fixture and all seven profiles | Exact derivative and selected role adapters open in isolated contexts, with retained quotas and no production output or handle. |
| AC-02 | Authority and safety boundaries | Linux negative, cancellation, fork, guard and ownership tests plus review | Both grants are rechecked, all derivative guards fail closed, old F16 capability cannot be forged, native resources release on failure. |
| AC-03 | Compatibility and evidence | Linux original F16 shared tests and non-synthetic build, fixture identity inspection, diff checks | Original behavior remains intact, fixture limitations and prior Q4 concern are recorded, no quality or authority claim is inferred. |
