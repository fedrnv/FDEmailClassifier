---
schema: fdtasks-spec/v3
id: FDEC-288
title: "Bind quantized shared-base candidates to authorized provenance"
type: Task
area: ai
component: quantized-shared-candidate
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-267, FDEC-285, FDEC-286, FDEC-287]
created_at: 2026-12-06T04:23:26.102Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Prepare an internally checked quantized shared-base candidate with independently authenticated derivative scope and retained exact files."]
  packets: ["Bind original and derivative authority, verify and retain the selected derivative and adapters with fail-closed rechecks, and test the complete preparation boundary."]
  independent_acceptance: false
  boundary_reason: "Derivative authorization and retained component identity are inseparable at the candidate preparation boundary."
---

# FDEC-288 - Provenance-bound quantized shared candidate

## Goal and scope

The owner prioritizes CPU model optimization before integration, excluding
pruning and CUDA. FDEC-287 reports promising Q8 measurements but Q4 differences.
Extend internal shared-base preparation to support an explicitly described
Q8_0 or Q4_K_M derivative without treating the original F16 signature as
authorizing the derivative. Authenticate a strict derivative record and a
separate derivative-scoped signed language-use grant from independently
configured trust inputs. Bind the exact original manifest and source base,
derivative digest, size and format, and the original two adapter identities and
sizes. Check issuer, installation, language, description and current status
scope consistently; recheck both original and derivative signed uses and preserve
fail-closed invalidation. Retain the immutable budget-accounted derivative base
and only requested adapters, with no unnecessary F16 snapshot. Preserve existing
F16 behavior, profiles and defaults. No public admission, production worker,
real-mail processing, quality approval, pruning, CUDA or FDFiles work is added.
Do not infer quality or legal rights from cryptographic checks. Q4 remains an
unqualified candidate.

Use synthetic signed records and files only. Directly test all profiles, exact
retention and quota release, original and derivative tampering, unsigned or
mismatched scope, status and grant rechecks, and F16 compatibility. Native
consumption and role output qualification are a subsequent separate boundary.

Allowed paths: crates/core/src/models/selected, this task's evidence/events and
its first closure version request. Preserve all unrelated and accepted files.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Scoped authenticated lineage | Synthetic signed derivative and original manifest boundary tests | Exact original and derivative identity, format, adapters, issuer and separately signed use scope match; mutations fail closed. |
| AC-02 | Selected protected candidate | Linux synthetic profile, snapshot and quota tests | Only requested adapter snapshots and the exact derivative base are retained; F16 is verified but not retained, and quota is released. |
| AC-03 | Current authority and compatibility | Synthetic recheck, revocation, tampering and existing F16 tests | Both grants are rechecked with invalidation on failure; original F16 behavior remains unchanged and no runtime use or quality approval is implied. |
