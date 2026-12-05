---
schema: fdtasks-spec/v3
id: FDEC-274
title: "Compare private quantized provider classifications"
type: Task
area: ai
component: quantized-provider-comparison
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-267, FDEC-273]
created_at: 2026-12-05T18:38:31.254Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Measure F16, Q8 and Q4 general-provider output agreement on a fixed private artificial corpus."]
  packets: ["Verify the restricted private operation and exact components, run the pinned native generation and compare strict-schema outputs for both providers."]
  independent_acceptance: false
  boundary_reason: "The paired classification comparisons require the same verified inputs, completion semantics and isolated diagnostic context."
---

# FDEC-274 - Private quantized provider comparison

## Goal and scope

The owner prioritizes non-pruning model optimization before FDFiles integration.
FDEC-267 compared one artificial input per provider using a CLI, while FDEC-273
examined only security features. Compare both exact selected general providers
and their respective private Q8_0 and Q4_K_M derivatives on at least 16 newly
generated artificial inputs with varying themes, language fragments and lengths.
Use the pinned native `fdec_model_generate` implementation, the exact selected
prompt descriptor and matched CPU settings. The local binary must record native
completion and error codes and the project's strict schema parser must validate
outputs; compare topic sets, priority and suggested action against each own F16
baseline. Invalid or unfinished output is an observed outcome, not a pass and
not a reason to repeat unchanged. Report aggregate counts without publishing
corpus contents, outputs, individual responses, weights or private hashes.

Record a new scoped assessment and independent review before executing this
operation. Verify exact F16/Q8/Q4 provider identities from FDEC-267's protected
conversion evidence and authenticate the original prompt descriptor. Generate
and retain the same root-private corpus once and cryptographically bind its
digest to every case record. Protect model, corpus and prompt with sealed
anonymous files; use a strictly private bounded CPU-only unit for one model at a
time. Check original and derivative identities before and after. No production
guard changes, real mail, historical rows, network inference, pruning, public
models, deployment, release or FDFiles integration.

The non-shipped standalone probe calls low-level generation only after supervisor
identity verification. It does not execute the full `classify_evaluated` path or
its production hash/token guard and must not be used for real mail or called a
model admission. The corpus is artificial and unlabeled; agreement, validity
and single-run timing cannot establish accuracy or security quality. Current
rights, origin, security and real-mail gates remain open.

Allowed paths: this task's scripts, append-only evidence and events and its first
closure version request. No production behavior changes. The owner-authorized
VPS may be used for private CPU-only bounded diagnostics.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Scope, exact inputs and isolation | Record focused assessment and independent review; verify provider and prompt identities, sealed inputs, corpus binding, network and resource limits | Narrow private operation is traceable, bounded and does not create general authority. |
| AC-02 | Paired provider generation | Run six provider/format cases on the same artificial corpus with native completion codes and strict schema validation | Report all 96 response outcomes and paired agreement, including invalid or unfinished responses without hiding failures. |
| AC-03 | Aggregation and preservation | Independently recompute published aggregates, rehash original and derivative files and inspect diagnostics | Aggregates and limitations are correct, files unchanged, and no accuracy, full SDK or model-admission claim follows. |
