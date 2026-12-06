---
schema: fdtasks-spec/v3
id: FDEC-299
title: "Preserve a precise general-classifier context signal"
type: Task
area: ai
component: general-context-signal
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-293, FDEC-298]
created_at: 2026-12-06T14:52:25.409Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Preserve native context exhaustion separately in an opt-in internal general-classification path."]
  packets: ["Add a precise internal classifier result and exercise guard, tokenization and generation errors while preserving legacy behavior."]
  independent_acceptance: false
  boundary_reason: "A useful signal requires consistent handling across all general-classifier native operations and unchanged legacy behavior."
---

# FDEC-299 - Precise general context signal

## Goal and scope

The owner prioritizes model optimization before FDFiles integration, excluding
pruning and CUDA. FDEC-298 found that a smaller context rejects long inputs at
the native guard and can mask generation-reserve overflow as a fallback result.
Provide an opt-in crate-private evaluated general-classification operation that
reports the native backend's context limit distinctly at guard, tokenization,
and generation, while retaining existing public classifier semantics.

Do not treat byte or descriptor limits, truncation, invalid or unsafe input,
backend failure, malformed output, cancellation or deadline as native context
exhaustion. Cancellation takes precedence when observed. A context signal means
only that an operation did not fit; it does not identify which text caused it,
authorize retry or supply model-use authority. Do not retry automatically, drop
text, change prompts, model thresholds, security behavior or public errors.
The security encoder and transport through the shared worker are follow-up work;
this task must not claim those are implemented or infer route provenance.

Use deterministic synthetic mock models and no actual mail, weights, CUDA,
pruning, model distribution, production service, FDFiles integration or release.
Preserve accepted records and unrelated files. Review changes independently.

Allowed paths: crates/core/src/classifier, this task's evidence/events and its
first closure version request.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Native guard, tokenizer and generation context failures | Synthetic controlled model at each operation | Opt-in path returns the distinct context signal and never returns a partial or fallback success for that condition. |
| AC-02 | Other errors and stopping | Synthetic byte and descriptor limits, truncation, invalid or unsafe input, backend failure, malformed output, cancellation and deadline | None is misidentified as native context; stopping wins over a simultaneous native context error. |
| AC-03 | Existing classifier contracts | Focused existing and new synthetic regression tests and independent review | Public APIs and legacy fallback/error behavior remain unchanged; no retry or authorization is implied. |
