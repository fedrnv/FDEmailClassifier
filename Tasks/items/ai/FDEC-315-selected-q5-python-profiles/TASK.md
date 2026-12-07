---
schema: fdtasks-spec/v3
id: FDEC-315
title: "Verify selected Q5 role profiles through the installed Python interface"
type: Task
area: ai
component: selected-q5-python-profiles
epic_id: FDEC-EPIC-D003
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: [FDEC-295, FDEC-312, FDEC-313, FDEC-314]
created_at: 2026-12-07T09:49:00.000Z
created_by: codex-recording-owner-request
atomicity:
  outcomes: ["Verify the selected optimized Q5 worker and role profiles through an installed private Python interface using invented inputs."]
  packets: ["Build and qualify a private installed wheel, run bounded selected-model profiles and compare their results with retained full-profile evidence."]
  independent_acceptance: false
  boundary_reason: "The installed interface, selected model identity, role outcomes and independent accounting must be verified together."
---

# FDEC-315 - Selected Q5 Python role profiles

## Goal and scope

The owner prioritizes model optimization before FDFiles integration and excludes
pruning and CUDA. FDEC-314 measured the selected private Q5 base and two
adapters through a Rust diagnostic; the installed Python wheel was checked only
with random technical weights. Verify the selected Q5 through the published
Python interface, including all seven nonempty role subsets, before choosing
an integration architecture. This D003 task does not resume or close FDEC-032,
whose authorized overlapping software work excludes trained weights.

Use the exact FDEC-313 selected base, adapters, prompt, heads, calibration and
retained invented corpus. Before selected inference, independently assess this
specific bounded operation and its source/rights scope. Verify the selected
lineage and inputs, build source and installed extension, test issuer and exact
private guard independently of signed use. Demonstrate ordinary-wheel denial
and a technical positive path first. Create an owner-private, non-distributable
wheel with only the exact separately qualified selected tuples; test signatures
and observations are fixtures, not a model-use grant. Never alter production
guards, fabricate real authority or publish model identities, weights, keys,
input text, individual results or vectors.

Run the seven profiles in sequential isolated CPU processes on the authorized
VPS, with two CPU threads, adaptive 1280-to-2048 context, F16 K/V, the 512-token
physical microbatch and invented inputs. Use fixed, explicitly recorded case
selection and account for every role, request, schema, error and completion.
Check receipt binding and same-worker recheck, and compare the full-profile
outputs to the matching retained FDEC-313 baseline. Compare partial profiles
with the matching full-profile results without treating omitted or unknown
security decisions as clear. Record resource and timing observations, memory
pressure and limits, including failures and unrun cases. Preserve partial runs;
do not silently retry an unchanged case. No quality, accuracy, protection,
current rights or capacity claim follows from a small invented corpus.

Use private network namespaces, restricted sockets, root-private files, no swap,
bounded CPU, memory and runtime, disabled core dumps, and verify identities
before and after each case. Test the launcher, failure and accounting paths with
synthetic fixtures before selected inference. Have a separate reviewer check
scope and aggregate accounting. No real or historical mail, training,
calibration or threshold changes, FDFiles work, external distribution,
deployment or release is in scope. Prior Q4/Q8 security drift, lack of positive
security findings and incomplete production authority remain open.

Allowed paths: this task's scripts, evidence and events and its first closure
version request. Preserve prior evidence, original artifacts and unrelated work.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Scope and private installed build | Independently review scope, verify selected inputs and wheel, and exercise default denial and a technical positive path | Exact selected identities and the private wheel are bound without a production grant. |
| AC-02 | Selected Q5 Python profiles | Run seven sequential bounded role-profile cases with invented inputs and account for receipt and recheck outcomes | Every selected case and role is accounted for, including failures, omissions and resource observations. |
| AC-03 | Comparison and independent review | Compare paired full and partial results, retained baseline and aggregate evidence | Results and limitations are independently reviewed without exposing private data or claiming release readiness. |
