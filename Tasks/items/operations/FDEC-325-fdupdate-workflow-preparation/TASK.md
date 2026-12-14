---
schema: fdtasks-spec/v3
id: FDEC-325
title: "Prepare the inactive manual FDUpdate publication workflow"
type: Task
area: operations
component: fdupdate-release-preparation
epic_id: FDEC-EPIC-D011
size: medium
initial_priority: P2
initial_status: Planned
initial_dependencies: [FDEC-323]
created_at: 2026-12-14T12:07:51Z
created_by: codex
atomicity:
  outcomes: ["Produce one locally verified inactive manual FDUpdate workflow template with artifact admission."]
  packets: ["Wire a protected manual workflow to repository-owned staging and the canonical FDUpdate publisher, with local fixtures."]
  independent_acceptance: false
  boundary_reason: "The workflow and admission checks form one publication preparation contract."
---

Use published main 6d827f863699dd93125682c5dc3c68608a2d3f0b and FDUpdate publisher revision 08eb43300c7052902f57b722586ba7e564009e9f. The owner authorized local preparation ahead of D007. Scope is docs/release/fdupdate and associated task records. FDEC-050 and FDEC-052 retain their activation and delivery scope. Release requires completed D007 security and privacy, D008 qualification, explicit operator authorization, plus separate exact model admission and redistribution rights for any model. Keep the template outside active workflows. No uploads, hosted tests, secrets, model acquisition or live environment changes.

| AC ID | Scenario and trusted local check | Expected result |
| --- | --- | --- |
| AC-01 | Inspect the template and transitive command graph and run its local synthetic contract test. | Manual exact-ref protected flow, pinned upstream publisher, deterministic repository-manifest staging and simulated publisher handoff. |
| AC-02 | Run local synthetic tests for missing gate, invalid or swapped artifact identity, missing model rights and over-cap stock metadata. | Each invalid candidate fails closed before publisher handoff; SDK needs no model authority. |

Record exact candidate and rules, local inputs/results and cleanup. Independent D011 gate/review and future D008 activation checks remain applicable.
