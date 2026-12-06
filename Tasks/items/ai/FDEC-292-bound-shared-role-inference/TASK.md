---
schema: fdtasks-spec/v3
id: FDEC-292
title: "Bind shared Q8 role inference to selected prompts"
type: Task
area: ai
component: bound-shared-role-inference
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-288, FDEC-289, FDEC-290, FDEC-291]
created_at: 2026-12-06T06:33:51.321Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Provide an internal shared quantized session with role-bound guarded classifier and security feature operations."]
  packets: ["Bind checked prompts and exact isolated roles to bounded operations and verify rejection, cancellation, lifecycle and compatibility with technical fixtures."]
  independent_acceptance: false
  boundary_reason: "Role operations are safe only with verified prompt binding, guard enforcement and exclusive native lifetime together."
---

# FDEC-292 - Bound shared role inference

## Goal and scope

The owner prioritizes model optimization before integration, without pruning or
CUDA. FDEC-289 opens a selected quantized base with isolated adapter and security
contexts, FDEC-290 provides scoped guards, and FDEC-291 tested the selected guard
on invented data. Provide an internal-only quantized shared session operation for
each general role and for the unadapted security encoder, so the existing
classifier's controlled evaluated-prompt and security feature pipelines can use
the shared contexts. Bind each general role to its own prompt parsed and checked
against the exact retained signed candidate; do not accept a caller-selected
prompt or expose raw model handles or unguarded generation. Security features
must use only the unadapted role and the existing canonical guarded input path.
Preserve default guard denial, explicit role subset, CPU-only behavior, PID and
exclusive borrow, cooperative cancellation and cleanup. Both original and
separately scoped derivative grants remain rechecked at native open, and no
point-in-time check is a current-use or publication authority. Preserve the F16
and existing worker paths and do not enable a production worker or public API.

Test with signed synthetic fixtures and randomly initialized technical Q8 base
and nonzero synthetic adapters, never real mail or real trained weights. Cover
all seven profiles, correct role/prompt association, guard denial and exact
private tuple allowance, special-token rejection, missing role, swapped or
unrelated prompts, cancellation and ownership/lifetime. Generation from a random
model may abstain; distinguish guard and route execution from valid output.
Include F16 compatibility, non-opt-in build, focused negative controls and an
independent engineering review. Record exact commands, fixture limitations and
results. This does not establish output quality, current rights, safety of real
mail, capacity, deployment or release; Q4 is not qualified. No training,
pruning, CUDA, real mail, production service, model distribution or FDFiles work.

Allowed paths: crates/core/src/inference, crates/core/src/models/selected,
this task's evidence/events and its first closure version request. Preserve
unrelated and accepted files.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Bound role operations | Linux technical Q8 synthetic candidate with both prompts and all role profiles | Each operation uses its exact retained role and prompt or unadapted security context; absent and swapped roles fail closed. |
| AC-02 | Guard and lifetime boundaries | Default and private technical builds; special-marker, wrong-purpose, cancellation, PID and cleanup checks | Guards remain required, unqualified/invalid calls fail, native handles do not escape and resources release. |
| AC-03 | Compatibility and review | Focused F16 tests, non-opt-in build and independent review | Existing F16 and worker behavior is unchanged; evidence records precise limitations and no authority or quality claim. |
