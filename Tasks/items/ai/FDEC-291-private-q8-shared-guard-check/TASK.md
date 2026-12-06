---
schema: fdtasks-spec/v3
id: FDEC-291
title: "Verify selected Q8 shared tokenizer guards privately"
type: Task
area: ai
component: private-q8-shared-guard-check
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-267, FDEC-279, FDEC-287, FDEC-289, FDEC-290]
created_at: 2026-12-06T05:38:36.553Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Verify the exact selected Q8 base and two selected LoRA adapters through scoped shared tokenizer guards on invented inputs."]
  packets: ["Independently assess the bounded private scope, verify original and derivative lineage, run isolated ordinary and private guard controls, and independently recount aggregate observations."]
  independent_acceptance: false
  boundary_reason: "A private guard result is meaningful only with exact provenance, isolation, negative controls and independently checked observations."
---

# FDEC-291 - Private selected Q8 shared guard check

## Goal and scope

The owner prioritizes model optimization before FDFiles integration and excludes
pruning and CUDA. FDEC-287 privately compared the exact selected Q8 base and the
two selected adapters; FDEC-290 tested its new role-scoped guard only with a
random technical model. Verify the actual selected Q8 derivative and both
authenticated-manifest adapter identities against original F16 source and
FDEC-267 conversion/inspection evidence before and after this separate private
diagnostic. Do not claim individual adapter signatures or rely on metadata
alone as proof of the complete tokenizer guard.

Use a separately reviewed bounded scope, an owner-private build-time tuple list,
sealed snapshots and synthetic/test-only issuer and documents where needed.
Execute the FDEC-289/FDEC-290 shared Rust bridge on invented strings, with
ordinary-build default denial and private exact-role controls. Exercise both
general roles and unadapted security, safe ASCII/Unicode, all 27 special token
markers, wrong purposes, role/adaptor swaps, incorrect spans, cancellation,
and role-context isolation. Check origin, exact inputs, resource/CPU/network
isolation, exit states and all errors; preserve individual observations and
identities privately. An independent session reviews and recounts the bounded
result. If full bridge use is infeasible, report its exact limitation rather
than claiming full coverage. No actual or historical email, training, pruning,
Q4, publication, service, production use or FDFiles work.

Use at most one isolated CPU case at a time, private networking, restricted
sockets, 9 GiB memory, no swap, at most two CPUs, bounded task count and runtime.
Do not place private hashes, weights, invented individual inputs, results,
vectors, keys or generated private builds in Git. These checks do not prove
accuracy, security protection, actual-mail rights or release qualification.

Allowed paths: this task's scripts, evidence and events and its first closure
version request. Preserve all unrelated and accepted files.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Private scope and source identity | Independent scope review; pinned manifest, original base, adapter, derivative and inspection checks before/after | Exact owner-approved synthetic diagnostic inputs and isolation are verified without exposing private data. |
| AC-02 | Selected Q8 shared guards | Isolated default-deny and private exact-role CPU cases on invented strings | Safe input and 27 special markers, wrong roles/purposes, span errors and cancellation are accounted for; no real mail or unqualified admission. |
| AC-03 | Independent accounting and limitations | Independent recount of protected records, exit/resource proofs and tested source | Results and limitations are accurately summarized; full classifier quality, rights and release remain separate. |
