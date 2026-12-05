---
schema: fdtasks-spec/v3
id: FDEC-281
title: "Diagnose synthetic security abstentions across model formats"
type: Task
area: ai
component: security-abstention-diagnosis
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-273, FDEC-280]
created_at: 2026-12-05T23:06:41.162Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Identify and verify the reasons for security abstentions in the protected FDEC-280 synthetic comparison."]
  packets: ["Reproduce bound encoder features and unchanged head decisions, compare against retained full-runtime outcomes, and aggregate abstention reasons by intended group and format."]
  independent_acceptance: false
  boundary_reason: "Attribution is meaningful only when the reproduced decisions are checked against the exact retained full-runtime cases."
---

# FDEC-281 - Synthetic security abstention diagnosis

## Goal and scope

FDEC-280 found that all eight intended phishing and all eight intended spam
examples returned unknown from their respective security heads in F16, Q8 and
Q4. Diagnose the existing protected 24 invented inputs through the exact
respective selected encoders and original security heads and calibration,
without changing production code, guard, models, thresholds or decisions.
Use the unchanged security arithmetic to count unsupported, unmeasured,
outside-validation-range and uncertain-band reasons as well as clear and
flagged decisions, grouped by the same author-intended labels. Compare every
reproduced head decision against the retained bound full-runtime output for
the identical input and format. Clearly report mismatches or inability to
attribute, never substitute a standalone result for the full-runtime outcome.

Use owner-authorized CPU-only private VPS resources, a fresh scoped assessment,
isolated bounded processes, private generated-only inputs and original exact
model and metadata identity checks before and after. Keep texts, per-input
outcomes, feature vectors, scores, private identities and weights root-private;
publish aggregate counts only. FDEC-273's standalone low-level probe does not
exercise the full production security guard: retain that limitation and do not
claim production equivalence without matched evidence. No real/historical
mail, training, calibration changes, pruning, CUDA, public model distribution,
deployment, FDFiles integration or release. Failed cases are recorded and are
never silently retried unchanged.

Allowed paths: this task's scripts, evidence and events and its first closure
version request. No production source changes.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Private synthetic evidence and exact inputs | Scoped assessment; verify corpus, retained outcomes, encoders, security heads and calibrations before and after; bounded isolated CPU cases | Traceable original inputs and synthetic scope, no real mail or model admission. |
| AC-02 | Reproduced security decisions | Run the three formats against 24 existing invented examples and compare each head to the corresponding FDEC-280 full-runtime result | Every case is matched or an explicit error or mismatch is reported; no unsupported causal claim. |
| AC-03 | Reasons for abstention | Count each existing decision reason by format and intended group with separate aggregate verification | Correct grouped aggregate, no private per-input values, no accuracy or real-mail claims. |
