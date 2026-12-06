---
schema: fdtasks-spec/v3
id: FDEC-303
title: "Compare selected worker profile outputs"
type: Task
area: ai
component: worker-profile-output-comparison
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-294, FDEC-302]
created_at: 2026-12-06T17:34:43.459Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Measure output differences among the selected Q8 worker role profiles using retained invented cases."]
  packets: ["Verify the protected prior evidence and independently recount matched full and partial profile outputs and resource trade-offs."]
  independent_acceptance: false
  boundary_reason: "A useful profile comparison must tie output differences to the actual roles and existing resource observations."
---

# FDEC-303 - Selected worker profile output comparison

## Goal and scope

The owner prioritizes model optimization before FDFiles integration and excludes
pruning and CUDA. Reuse the seven protected FDEC-294 selected Q8 shared-worker
profiles and the same 24 invented cases; no model inference is necessary. Compare
full profile (both general providers plus security encoder) against each retained
partial profile on matching indexes. Report exact pairing and errors, full-result,
topics, status, priority, action and security differences; account for unknown,
clear and flagged transitions separately for each security head and for omitted
roles. Relate each comparison to its already verified profile resource and timing
observations. The profiles are distinct functional configurations: a disabled
security role or an unknown result cannot be presented as a safe result.

Verify the authoritative original corpus, source/build and profile case/terminal
bindings, non-stub/test-only flags, decode counts, strict result schema and
corresponding retained resource observations. Preserve incomplete or invalid
records as failures, not silently excluded pairs. Use a protected, isolated,
read-only CPU recount on the authorized VPS and a separate independent recount;
commit only aggregates and non-sensitive scripts. No raw cases, individual
outputs, private identities, private model hashes, model weights, vectors or
credentials may be published. No new selected-model execution, real mail,
training, production rights claim, deployment, distribution, FDFiles work or
release is authorized by this task.

One run per configuration and 24 invented cases are not a statistical accuracy,
security or capacity evaluation; intended groups are not independently validated
labels. Distinguish a missing role, a provider fallback, and an unknown security
decision; FDEC-294 decode counters do not establish provider completion. Report
prior Q8 and Q4 security discrepancies and any limitations of the retained evidence.
Use root-private access, no network in the recount unit, bounded CPU/memory, and
preserve all accepted materials and unrelated files.

Allowed paths: this task's scripts, evidence and events and its first closure
version request. Do not modify previous tasks or protected observations.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Retained evidence and scope | Check original source, corpus, case and terminal bindings, result schema and prior scope; reject invalid or incomplete data | Exact FDEC-294 invented cases and role masks are bound without any new model execution. |
| AC-02 | Matched profile outputs | Compare each of six partial profiles with all-role results by paired index; tally full and field differences and security transitions | Every case is accounted for, omitted roles and unknowns stay explicit, and existing resources are reported with limits. |
| AC-03 | Independent accounting | Independent recount of paired fields, transitions, provenance and resource evidence; negative fixture checks | Reproducible privacy-preserving aggregates and clear limitations, with no release or quality claim. |
