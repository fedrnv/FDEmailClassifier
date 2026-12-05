---
schema: fdtasks-spec/v3
id: FDEC-267
title: "Prepare private quantized selected-model candidates"
type: Task
area: ai
component: selected-model-quantization
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-265, FDEC-266]
created_at: 2026-12-05T14:17:00Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Prepare and measure separate private Q8 and Q4 variants of the three exact selected GGUF models on synthetic inputs."]
  packets: ["Assess this private derivative operation, independently authenticate source and tool identities, create isolated quantized outputs, and compare bounded CPU measurements without real data."]
  independent_acceptance: false
  boundary_reason: "The private candidate files and their measured provenance and limitations must be assessed together before they can inform model-configuration work."
---

# FDEC-267 - Private quantized selected-model candidates

## Goal and scope

The owner requested configurable one-to-three model roles and quantization
before integration. Assess the exact private derivative operation using the
existing source and rights evidence and independent review. If supported,
create separate Q8_0 and Q4_K_M copies of the authenticated selected provider
833, provider 1234 and base-encoder GGUF files using the pinned llama.cpp CPU
tool. Preserve and recheck all original bytes. Use a protected, isolated VPS
workspace, bounded resources, no external inference or network, no importance
matrix from historical data, no training or real email, and no public model
publication. Record exact input/output/tool hashes, sizes and commands without
placing weights, credentials, actual model output or private data in Git.

Where the available CPU tool supports the model role, compare baseline and
quantized variants on identical invented inputs and record aggregate validity,
resource use and timing. If a role cannot be exercised by the existing tool,
record the reason and preserve the converted artifact for later SDK evaluation;
do not fabricate an accuracy result or bypass a hash-bound model guard. Neither
one synthetic message nor file size is proof of classification quality or full
runtime memory. New files are new candidate identities and need their own
configuration, quality, authority and release checks. The user authorized the
private project VPS and the new optimization; no real-mail use or distribution
follows from it.

Allowed implementation paths: this task's append-only evidence and events and
its first-closure version request. Private generated candidates and transient
tools remain outside Git. If a concrete applicable restriction or a reliable
resource boundary cannot be established, stop before model transformation.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Private conversion scope and exact inputs | Independently assess existing component/source evidence; verify original model hashes, pinned tool source, private storage and resource limits. | A traceable narrow operation with no invented rights, no real mail and no unprotected inputs. |
| AC-02 | Q8 and Q4 derivatives | Convert each of the three GGUF files in an isolated bounded environment; record output identities and compare original hashes afterward. | Six separately identified private outputs or an honest concrete failure with originals unchanged. |
| AC-03 | Resource and behavior observations | Run supported model roles on synthetic input with identical settings; compare schema, timings and peak memory where possible, noting unsupported roles. | Bounded aggregate results distinguish file-size savings, actual memory and unproven quality; no real-message or release claim. |
