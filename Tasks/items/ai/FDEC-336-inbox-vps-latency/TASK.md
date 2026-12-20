---
schema: fdtasks-spec/v3
id: FDEC-336
title: "Sort individual Inbox emails within the VPS latency limits"
type: Task
area: ai
component: inbox-vps-latency
epic_id: FDEC-EPIC-D015
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-332]
created_at: 2026-12-20T06:59:50Z
created_by: "owner-requested Inbox latency Goal"
atomicity:
  outcomes: ["Return usable request-bound Inbox topics through learned inference on the current VPS within both latency limits."]
  packets: ["Deliver the bounded outcome and verify its direct boundaries."]
  independent_acceptance: false
  boundary_reason: "A single model and its host-facing request and result path are required to measure and verify the outcome."
---

# FDEC-336 Sort individual Inbox emails within the VPS latency limits

Build on the verified FDEC-332 request and authority contracts. Use an
approved candidate that meets the targets or a compact model fitted on
lawfully usable inputs. Preserve full selected-package, existing retained
833 topic and stable C ABI compatibility. Version the learned artifact,
use distinct frozen held-out messages, and document provenance and output
limits. Report category matches, mismatches and abstentions. A fixed-label
fallback, rule-only sorter, random model or fake backend cannot satisfy this
item.

Implementation scope is topic admission, normalization and inference in
crates/core, the corresponding Python SDK surface and tests, versioned
model/schema and training files, targeted benchmark and verification files,
and the item's lifecycle records. Use the existing current VPS
(87.106.11.14) through authorized SSH for a private isolated bounded run.
Exclude production rollout, unrelated services, live mail, private
credentials and datasets, FDFiles changes, unlicensed models or data, and
model redistribution without applicable authority. Fail closed on invalid
model identity or authority and preserve Inbox availability on rejection.

| ID | Scenario and expected result |
| --- | --- |
| AC-01 | The installed host SDK invokes real learned inference and returns usable version-1 request-bound topics for several different held-out Inbox categories and safe abstention for unclear input. Exact source, configuration, artifact and held-out workload are recorded together with per-category outcomes. |
| AC-02 | Direct tests preserve cancellation, input and authority binding, rejection behavior, retained topic and full selected interfaces and the stable C ABI. |
| AC-03 | On the current VPS, after explicit warmup, send each fixed held-out email individually and sequentially through the shipping host entry point. From local request acceptance through normalization, per-message learned inference, trusted binding and decoded usable result, every sample is at most 150 ms and the arithmetic mean is at most 60 ms. Retain every outcome including failures, timeouts and slow samples, report cold start separately, and record exact run, corpus and artifact evidence. |

Use focused boundary checks plus the exact host benchmark identified in
readiness. Use a monotonic timer, fixed declared resource budget, and no
repetitions added or deleted in response to timing. A failed sample fails
acceptance. Remove owned fixtures, process and staging files after evidence
capture.
