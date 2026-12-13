---
schema: fdtasks-spec/v3
id: FDEC-317
title: "Adopt FDTasks 5.13 developer rules from FDOS"
type: Correction
area: governance
component: developer-policy
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-13T17:10:16Z
created_by: codex
atomicity:
  outcomes: ["Publish the FDTasks 5.13 common contract and local rules for manual development."]
  packets: ["Pin the upstream policy, update the developer entry points and verify the adoption boundary."]
  independent_acceptance: false
  boundary_reason: "The policy identity and its entry points define a single developer contract."
---

# FDEC-317 - Adopt FDTasks 5.13 developer rules from FDOS

At published base 3a91162f0c2003a872009580df2c52773a1073e3, FDEC-102 points developers to 5.7.
The requested FDOS developer baseline is FDTasks 5.13, published by
FDOS-1204 at fedrnv/FDOS commit 034e0999376859d0bd5ae31988e11d00f59f78a1.
Bring startup, task context, objective review and local repository rules into
the manual developer contract. Keep native/automated activation separate.

Scope: AGENTS.md, DEVELOPMENT.md, REPOSITORY_RULES.md, Tasks/AGENTS.md,
Tasks/FORMAT.md, Tasks/README.md, Tasks/developer-policy.json, a new immutable
policy and adoption document, Tasks/LIFECYCLE_VERSION_HISTORY.md, and this item's
events, evidence and first closure request. If proposed rule routing requires an
unqualified runtime path, block that path and retain its actual version.
Preserve accepted records and active ownership. Keep product code and hosted
workflows outside this correction.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Exact FDOS source and short developer entry points | Compare source bytes, Git blob and SHA-256, then resolve local entry point links and hash pins | Identical policy and readable current sources |
| AC-02 | Compatibility, owner claims and startup | Inspect scoped diff against the published base, compare native projection behavior, verify administrator rights and the continuation handoff | Historical records and native version preserved, fresh readiness required, startup limitations identified |
