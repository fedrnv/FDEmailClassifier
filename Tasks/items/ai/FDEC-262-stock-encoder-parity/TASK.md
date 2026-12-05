---
schema: fdtasks-spec/v3
id: FDEC-262
title: "Verify stock Qwen CPU encoder parity"
type: Task
area: ai
component: stock-model-encoder-verification
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-05T01:45:00Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Measure whether the exact stock Qwen CPU feature encoder and its GGUF conversion agree on fixed synthetic inputs."]
  packets: ["Verify the pinned public stock snapshot and GGUF identity, compare tokenization and 1024-dimensional features, and record the result."]
  independent_acceptance: false
  boundary_reason: "The comparison is meaningful only when input, tokenizer, stock snapshot and converted encoder are bound together."
---

# FDEC-262 - Verify stock Qwen CPU encoder parity

## Goal and scope

The selected classifier's security heads expect 1024 features from the stock
Qwen3-0.6B encoder. The existing independent parity test uses a random
32-dimensional model, not the actual public stock encoder. On the authorized
local Linux environment compare the pinned Apache-2.0 Qwen stock snapshot and
the corresponding authenticated base GGUF on fixed artificial inputs, using
CPU only. These are stock base weights, not the project's trained providers,
security heads or calibration; no historical dataset or real mail is used.

Verify all pinned stock files and the exact GGUF hash before and after the
run. Compare tokenizer IDs without injected special tokens on a short and a
more-than-128-token canonical subject/body JSON input. Compute the producer's
last-128 final-hidden-state mean and RMS normalization in local PyTorch, and
compare all 1024 components to the actual production native shim on the same
input. Report finite values, shape, maximum absolute error, and the number of
components exceeding a predeclared exploratory absolute tolerance of 0.02;
this threshold is a screening bound, not a proven model-quality tolerance.
Fail the test if token IDs differ or any component exceeds that bound. Preserve
the owner-only snapshots and record source/toolchain identity and resource use.

The comparison does not establish MLX numerical parity, trained-model rights,
classification quality, admission of the selected complete bundle, FDFiles
activation or release. No CUDA, trained provider/head weights, raw mail,
dataset rows, keys or public weight distribution. Keep reference vectors
private and record only aggregate statistics in public evidence.

Allowed implementation paths: `training/scripts/` for the focused diagnostic,
`crates/core/src/inference/` for a directly affected diagnostic if required,
and this task's append-only evidence/events and first-closure request.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Pinned public stock and base GGUF | Verify exact source snapshot and GGUF bytes before and after. | Exact pinned identities; no other model or private inputs used. |
| AC-02 | Short and long synthetic feature parity | Compare actual tokenizer IDs, finite 1024-component CPU features and aggregate errors. | Exact token agreement and every component within the predeclared screening tolerance, or explicit failure with measured evidence. |
| AC-03 | Privacy, resources and failure behavior | Inspect execution environment, output and negative identity cases. | Local CPU-only bounded execution; no message data, weights, vectors or credentials in Git; mismatched inputs fail before inference. |
