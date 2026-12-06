---
schema: fdtasks-spec/v3
id: FDEC-295
title: "Evaluate a private Q5 shared-base worker candidate"
type: Task
area: ai
component: private-q5-shared-worker-comparison
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-267, FDEC-280, FDEC-287, FDEC-291, FDEC-293, FDEC-294]
created_at: 2026-12-06T09:27:11.855Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Measure a separately identified Q5 shared-base candidate through the selected full worker against the same protected Q8 baseline."]
  packets: ["Assess and verify the private conversion, construct the isolated test-only worker route, and compare paired outputs and resources with independent recount."]
  independent_acceptance: false
  boundary_reason: "The new private candidate and its guarded, comparable worker observations are inseparable from a useful optimization decision."
---

# FDEC-295 - Private Q5 shared worker comparison

## Goal and scope

The owner prioritizes model optimization before integration, excluding pruning
and CUDA. Assess this distinct private operation and, when supported, create
one separately identified Q5_K_M derivative from the exact selected original
F16 shared base, using the pinned CPU quantizer. Do not requantize Q8 or Q4,
modify originals or adapters, train, prune, use an importance matrix or feed
real/historical input or calibration samples to conversion. Preserve original
and derived private artifacts; verify original model, authenticated manifest,
adapters, quantizer/source and derivative before and after the operation, and
inspect GGUF tensor structure, tokenizer, architecture and effective types.
Existing security-head calibration parameters may be used for inference only.

Compare the exact Q5 base plus both authenticated adapters, original prompt,
security heads and calibration through the full FDEC-293 worker with the saved
FDEC-294 full-profile Q8 result, using the same 24 invented inputs, CPU,
context 2048, full physical microbatch, two threads and one attempt. Q5 is a
new identity and existing Q8 guard authority is not transferable. If necessary,
use only a narrowly scoped test-only source overlay in a separate protected
workspace and distinct private exact-tuple list, fresh synthetic grants and
owned observations; do not alter production format support or accepted source.
Check default denial, exact private tuples, native generation and no output
stub. Exercise a random technical Q5 fixture first and disclose quantizer
tensor fallback; separately inspect the actual selected Q5 tensor types.

Each process runs sequentially with private networking, restricted socket
families, no swap, bounded memory, CPU, tasks and time; preserve and reconcile
failed, partial or uncertain attempts instead of blind retry. Measure all
requests, errors and omissions, strict schema, decision changes, startup,
latency, process RSS and cgroup peak/events. Compare paired full wire results,
including each security field, against FDEC-294 and discuss FDEC-280/281/287
limits. Independently recount protected records and review the test-only
qualification. Never publish weights, private identities, individual examples,
outputs, vectors or credentials. No actual or historical email, service,
production deployment, model redistribution, FDFiles work or release. A small
invented corpus does not prove quality, protection, current rights or capacity.
Do not change security thresholds; retain the known positive-security abstention
and prior Q8/Q4 security findings in the report.

Allowed paths: this task's scripts, evidence and events and its first closure
version request. Preserve all unrelated and accepted files.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Private Q5 derivative | Independent scope assessment; authenticated originals and pinned quantizer verification; isolated conversion and GGUF inspection | One separate Q5 candidate with verified provenance and metadata or an honestly recorded bounded failure. |
| AC-02 | Full selected worker comparison | Technical preflight; isolated test-only default/private guards; paired 24-input full-worker case | Account for outputs, errors, changes, timings and memory versus the protected Q8 baseline, without presenting the test as production authority. |
| AC-03 | Independent accounting | Independent review and recount of protected provenance, outputs, resources and terminal state | Published aggregate is reproducible and limitations and unresolved safety and rights concerns are explicit. |
