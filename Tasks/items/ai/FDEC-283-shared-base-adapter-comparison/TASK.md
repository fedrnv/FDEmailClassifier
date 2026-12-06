---
schema: fdtasks-spec/v3
id: FDEC-283
title: "Verify shared-base LoRA inference as a CPU optimization"
type: Task
area: ai
component: shared-base-adapter-comparison
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-267, FDEC-280, FDEC-282]
created_at: 2026-12-06T01:06:45.300Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Measure whether one authenticated base and two selected LoRA adapters can safely replace separate provider model copies in a bounded synthetic CPU diagnostic."]
  packets: ["Authenticate and stage the exact base and adapters, compare adapter-isolated provider outputs and security features with their original baseline, and measure memory and timing under bounded CPU execution."]
  independent_acceptance: false
  boundary_reason: "The shared-base resource claim is meaningful only together with source identity, adapter isolation and paired behavior comparisons."
---

# FDEC-283 - Shared-base adapter CPU comparison

## Goal and scope

The owner prioritizes model optimization before FDFiles integration and excludes
pruning and CUDA. Both selected providers have authenticated GGUF LoRA adapters
for the selected base. An earlier two-token probe matched each merged provider.
Determine whether one loaded base model with two separately bound adapter
contexts and an unadapted security context can reduce actual memory while
preserving useful behavior on bounded invented inputs. Use exact authenticated
base, adapters and merged provider files; no quantization is needed in this task.
The original model snapshots and signed metadata remain intact.

Use the owner-authorized private VPS, CPU only, one case at a time, no swap,
network or sockets, and explicit memory, CPU and runtime limits. First assess
the scope and validate exact identities and technical setup. Verify identities
before and after. Compare at least the existing invented FDEC-280 corpus on both
providers to their own merged baselines using the same pinned runtime, prompt,
token limits, greedy decoding and strict result parser. Check switch/order or
context isolation so an adapter cannot bleed into another provider or the base
security feature extractor, using unchanged feature/head behavior or a clear
bounded diagnostic. Record complete output agreement and all errors, along with
actual process RSS, cgroup peak, startup and request timing for shared and
separate models; report cache, single-host and sample limitations. Never claim
quality from synthetic agreement or deploy a diagnostic. Inability to load an
exact input or a mismatch is evidence, not permission to bypass guards. No real
or historical email, training, production guard change, model admission,
public redistribution, deployment, release or integration. No individual
inputs, outputs, vectors, weights, credentials or private hashes in Git.

Allowed paths: this task's scripts, append-only evidence and events and its
first closure version request. Private artifacts remain protected outside Git.
A successful diagnostic is not a production implementation or release grant.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Scope, exact inputs and resource bounds | Inspect protected manifest and identities and technical setup, assess private operation, verify before and after | Exact components are authenticated and unchanged; bounded synthetic operation remains private. |
| AC-02 | Provider and base isolation | Run paired selected provider cases on identical invented inputs with greedy decoding and strict schema; test repeated/order-isolated adapters and unadapted security features | Account for every result and discrepancy; no adapter may affect another role undetected. |
| AC-03 | Resource measurements | Measure shared-base and separate-model cases on same CPU host with recorded process/cgroup memory and timings | Report measured behavior and limitations honestly, with no safety, accuracy, deployment or capacity claim. |
