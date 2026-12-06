---
schema: fdtasks-spec/v3
id: FDEC-294
title: "Measure selected Q8 shared worker profiles privately"
type: Task
area: ai
component: private-q8-worker-profile-comparison
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-267, FDEC-280, FDEC-283, FDEC-287, FDEC-291, FDEC-293]
created_at: 2026-12-06T08:11:11.386Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Measure the exact selected shared Q8 worker on the same invented corpus across every nonempty role profile."]
  packets: ["Verify the protected inputs and test-only worker, run isolated sequential profile cases, and independently recount results and resource measurements."]
  independent_acceptance: false
  boundary_reason: "The profile comparison requires exact protected provenance, the real worker path and independently checked outcomes together."
---

# FDEC-294 - Private Q8 worker profile comparison

## Goal and scope

The owner prioritizes model optimization before FDFiles integration, excluding
pruning and CUDA. Measure the exact selected FDEC-267 Q8 base, both authenticated
manifest adapter identities and original prompt, security heads and calibrations
through the FDEC-293 shared worker. Use only the same 24 invented FDEC-280
inputs. Compare all seven nonempty role profiles using separate sequential CPU
processes, context 2048, two threads, one request attempt and the baseline full
microbatch. This is a new bounded private diagnostic, not part of FDEC-293's
technical-model result, and not a production worker or current-use grant.

Independently assess the scope. Verify the signed original manifest, exact base
and adapter lineage, Q8 conversion and inspection, prompt, heads, calibration,
private tuple list, source archive, build and corpus before and after each case.
Use root-private test-only signed original/derivative grants and freshly supplied
owned observations. Ensure real native generation, no synthetic-output stub,
separate role contexts and default guard denial. Validate normalized inputs,
complete classification schemas and request errors; record every result,
including omissions, errors, timeouts and fallback limitations. Record setup,
startup, request times, retained snapshot size, process RSS, cgroup peak/events
and terminal state. Compare the full-profile classification and security fields
with the protected FDEC-280 Q8 results on matching indexes. Partial profiles
intentionally omit roles and are not quality differences. Record cross-case
comparability limits relative to FDEC-280 and FDEC-287.

Use one isolated root-private CPU case at a time, private networking, restricted
socket families, no swap, 9 GiB memory, at most two CPUs, 128 tasks and bounded
runtime. Preserve and reconcile partial cases instead of blindly retrying.
Independently recount the protected results and verify source/build/input
identity and terminal proofs. Publish only aggregate results; weights, private
identities, individual invented inputs, outputs, vectors and credentials stay
protected. No actual or historical email, training, Q4, CUDA, pruning, service,
production deployment, model distribution or FDFiles work. Measurements do
not establish statistical accuracy, security, rights, real-mail permission,
release readiness or a capacity guarantee. Report the FDEC-280 Q8 spam change
and prior Q4 security finding rather than suppressing them.

Allowed paths: this task's scripts, evidence and events and its first closure
version request. Preserve all unrelated and accepted files.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Protected source and scope | Independent scope review; signed/derived identity, corpus and build checks; isolation negatives | Exact selected inputs and separate test-only authority are verified without exposing private data. |
| AC-02 | Seven worker profiles | Sequential isolated CPU cases on the 24 fixed invented inputs | Account for every request, native decode, resource and timing observation; compare the complete profile with FDEC-280 Q8 and disclose missing roles. |
| AC-03 | Independent accounting | Independent recount of protected outputs, provenance, resource events and terminal proofs | Aggregates match retained records; limitations and unresolved quality/rights concerns are explicit. |
