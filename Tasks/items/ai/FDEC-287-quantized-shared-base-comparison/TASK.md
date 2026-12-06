---
schema: fdtasks-spec/v3
id: FDEC-287
title: "Compare quantized shared-base LoRA inference"
type: Task
area: ai
component: quantized-shared-base-comparison
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-267, FDEC-280, FDEC-283, FDEC-286]
created_at: 2026-12-06T03:35:20.440Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Measure and compare the selected shared-base LoRA diagnostic with its exact private F16, Q8 and Q4 base candidates on the same invented inputs."]
  packets: ["Verify the protected candidates and isolated shared-context diagnostic, run the three paired CPU cases, and independently validate resource and output aggregates."]
  independent_acceptance: false
  boundary_reason: "The comparison is meaningful only with provenance, context isolation, paired outputs and the corresponding resource observations."
---

# FDEC-287 - Quantized shared-base LoRA comparison

## Goal and scope

The owner prioritizes model optimization before FDFiles integration and
explicitly excludes pruning and CUDA. FDEC-267 created private Q8_0 and Q4_K_M
base candidates, FDEC-283 compared shared versus separate F16 execution, and
FDEC-286 connected a verified internal F16 bridge. Measure the combined shared
base plus two exact selected LoRA adapters at fixed scale 1.0, using the original
F16 base and exact FDEC-267 Q8 and Q4 base derivatives on the same 24 invented
FDEC-280 examples. This is a separate private, bounded CPU diagnostic, not use
of a production model, mail or classifier. Reuse the exact verified FDEC-283
standalone probe when appropriate and clearly distinguish it from FDEC-286 and
the complete guarded Rust runtime.

Before running, document the narrow use assessment and obtain independent
engineering review. Verify the signed original manifest, base and two adapter
identities, quantization and GGUF inspection records, derivative source binding,
tokenizer and format identity, prompt, invented corpus, native probe and harness.
Check the same protected files before and after each case. Seal each exact model
and adapter in immutable anonymous files; retain separate adapter contexts and
unadapted security context. Run one bounded root-private process at a time with
CPU, no network sockets or swap, restricted resources and no external inputs.
Reconcile each unit before advancing; do not retry failed functional work
unchanged or overwrite prior evidence. Preserve originals.

Record every provider return, completion, strict-schema validity, paired results,
context-order repeat and errors, plus unadapted finite security feature vectors
before and after each case and their cross-format difference on the selected
invented sample. Measure model weight and snapshot size, startup/preparation,
child peak RSS, cgroup peak and provider timing; describe sampling, cache and
system limits. Validate all protected records with an independent aggregate
checker and review. Publish only aggregate findings; individual inputs, outputs,
private component identities and weights stay protected. Explicitly report the
previous FDEC-273 Q4 phishing abstention-to-clear observation. No conclusions
about real-mail quality, production authority, security correctness, service
capacity, distribution or release may be inferred from invented examples.
No training, pruning, actual/historical mail, hosted execution, production
deployment, FDFiles work or model redistribution is included.

Allowed paths: this task's scripts, evidence and events and its first closure
version request. Preserve all unrelated and accepted files.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Protected source, candidate and diagnostic identity | Independent scope review, signed/quantized manifest and tokenizer preflight, technical adapter isolation and isolation-negative checks | Exact bound inputs and tools are verified, private scope and one-process CPU isolation hold, no real mail or unsafe network is used. |
| AC-02 | Paired format measurements | Sequential F16/Q8/Q4 shared-base runs on the same 24 invented examples with before/after integrity checks | Report every valid/invalid/unfinished provider result, repeats, security vector changes and resource/timing observations without suppressing differences. |
| AC-03 | Independent aggregate and limitations | Separate recount of protected binary records, identities and cgroup events; document commands, hashes, deviations and limitations | Report matches validated records and historical Q4 concern; no quality, permission, deployment or capacity claim is made. |
