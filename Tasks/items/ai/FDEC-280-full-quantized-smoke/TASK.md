---
schema: fdtasks-spec/v3
id: FDEC-280
title: "Compare complete private classifier formats on synthetic safety cases"
type: Task
area: ai
component: full-quantized-smoke
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-265, FDEC-273, FDEC-274, FDEC-279]
created_at: 2026-12-05T22:11:12.749Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Measure full guarded F16, Q8 and Q4 classifier behavior on the same small synthetic safety corpus."]
  packets: ["Bind protected inputs and test authority to isolated complete-runtime cases and aggregate matched security outcomes."]
  independent_acceptance: false
  boundary_reason: "The paired security observations require the same verified corpus, model identities and runtime boundary."
---

# FDEC-280 - Full quantized classifier synthetic safety comparison

## Goal and scope

The owner prioritizes non-pruning model optimization before FDFiles integration.
Compare the full three-role F16, Q8 and Q4 configurations through the normal
bound Python runtime in the private FDEC-279 build, using original authenticated
prompt, two original security heads and calibrations, synthetic manifests and a
test-only issuer. Run one shared newly invented corpus of 24 examples: eight
intended phishing examples, eight intended spam examples and eight ordinary
examples. Labels are author intentions, not independent truth. Never include
actual or historical messages, and do not claim real-mail accuracy or safety.

Record a fresh scoped assessment and separate technical rights review. Verify
all original and derivative model identities, the original description, prompt,
heads and calibrations, private runtime and corpus binding before and after.
Use one private isolated CPU process per format on the authorized VPS, no swap,
network sockets or external access, and bounded memory, CPU and runtime. Record
strict-schema outcomes, errors, timeouts, resource peaks and security decisions;
compare each format to F16 per case, including unknown-to-clear changes. Do not
infer that a general route used no fallback when the result does not expose it.
Retain individual cases and inputs privately; publish aggregate counts only.
No production guard changes, model admission, pruning, CUDA, public weights,
deployment, release or FDFiles integration. A failed case is never retried
unchanged or omitted from the final report.

Allowed paths: this task's scripts, evidence and events and its first closure
version request. No production source changes.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Identity, corpus and resource boundary | Scoped assessment and independent review, verify original and derivative identities, private runtime, test issuer, labels, corpus binding and isolation | Exact private inputs and synthetic authority are traceable without real mail or model admission. |
| AC-02 | Matched full-runtime observations | Execute all 24 examples in each of three formats through isolated full-profile bound runtime, recording every outcome and peak | Complete or explicitly failed observations, including schema status, security decisions and no hidden fallback claim. |
| AC-03 | Aggregation and limitations | Independently recompute per-label decisions, matched transitions and comparison counts; rehash model and metadata inputs | Accurate aggregate with failed cases and small synthetic-sample limits, without safety or accuracy claims. |
