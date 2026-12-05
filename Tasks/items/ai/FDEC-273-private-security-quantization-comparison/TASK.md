---
schema: fdtasks-spec/v3
id: FDEC-273
title: "Compare private quantized security features and specialist decisions"
type: Task
area: ai
component: quantized-security-comparison
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-267, FDEC-272]
created_at: 2026-12-05T17:59:02.611Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Measure the effect of Q8 and Q4 encoder quantization on security features and existing specialist decisions for fixed synthetic inputs."]
  packets: ["Verify the restricted private operation and exact components, extract features with the pinned native implementation, and compare the existing head and calibration results."]
  independent_acceptance: false
  boundary_reason: "The numerical and decision comparisons need the same verified inputs and bounded private diagnostic context."
---

# FDEC-273 - Private quantized security comparison

## Goal and scope

The owner prioritizes non-pruning model optimization before FDFiles integration.
FDEC-267 used a CLI embedding method that differs from the SDK security
extractor, and FDEC-272 measured startup only. Compare the selected F16 base
encoder with its exact Q8_0 and Q4_K_M private derivatives on a fixed set of
at least 16 newly invented, non-sensitive synthetic inputs. Use the same
pinned native `fdec_model_security_features` function and identical CPU settings,
then compare outputs of the two exact selected security heads and calibration
files through the existing Rust arithmetic. Record vector-distance summaries,
decision agreement and abstention counts, and numerical failures. These are
paired diagnostic comparisons, not accuracy or a production evaluation.

First record a scoped assessment of this new private operation, independent
review and identities, recognizing FDEC-265 authorized a different limited
experiment and FDEC-267 did not cover the heads or calibrations. Verify the
exact base and derivatives against the protected FDEC-267 record and verify
both original heads and calibrations against authenticated selected identities.
Operate only on the owner-authorized VPS, CPU only, one case at a time, with
private networking, socket restrictions, no swap, bounded CPU and memory and
root-only intermediate data. Preserve and rehash all original files. No real
mail, historical rows, external services, pruning, redistribution, deployment,
model admission or FDFiles integration. No inputs, feature vectors, individual
scores or weights in Git or logs; publish aggregate metrics only.

A separate test-only executable may invoke the low-level extractor after exact
identity verification. It does not execute `classifier::security::extract_features`
or its production tokenizer/hash guard and must never be treated as a full
SDK-path qualification or used for real mail. Do not modify or widen the
production guard or create any runtime/test feature that admits derivatives.
Protect exact hashed files against modification during use and fail closed on
unknown identities. Existing uncertain provenance, calibration rights and the
reported abstentions on positive security examples remain open.

Allowed implementation paths: this task's scripts, append-only evidence and
events and its first closure request; `crates/core/src/inference/tests.rs` only
for a non-shipped ignored local scoring test using existing head/calibration
APIs. No production behavior changes.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Scope, source and exact private input identities | Record focused assessment and independent review, verify original and derivative encoder identities and both head/calibration hashes, pinned native implementation and isolation | Narrow diagnostic scope is traceable, private, immutable and does not claim general authority. |
| AC-02 | Native extractor numerical comparison | Extract all three variants on the same fixed synthetic inputs with the exact native security feature function and compare finite vectors | Report reproducible counts and paired numerical drift without exposing input or vectors or claiming full SDK qualification. |
| AC-03 | Existing head and calibration behavior | Score the paired vectors using unchanged Rust `SecurityHead` and `SecurityCalibration` APIs and compare decisions, abstentions and failure counts | Publish correct aggregate differences and explicit limits; no accuracy, security certification or real-mail claim follows. |
