---
schema: fdtasks-spec/v3
id: FDEC-352
title: "Adopt FDTasks 5.15 from FDOS"
type: Correction
area: governance
component: developer-policy
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2027-01-01T20:30:52Z
created_by: codex
atomicity:
  outcomes: ["Adopt the FDTasks 5.15 manual development contract."]
  packets: ["Bind the FDOS source, developer entry points and Local archive rules."]
  independent_acceptance: false
  boundary_reason: "The workspace and archive requirements belong to the same developer policy."
---

# FDEC-352 - Adopt FDTasks 5.15 from FDOS

The owner requested migration from 5.13 at e031e49f5365cd6914375a8ae793f13a835e061f.
The existing checkout has external scratch and a linked worktree outside the project.
FDOS-1532 adopted FDT-503 at fedrnv/FDOS a0d35d71818d7d79d1718c8cb64c6e93427cdc85.
Pin the exact successor SHA-256 284cb77b3a864bc8fe53b821c26b37cd242b1d59877aa6cedda7a65ca2aaa501.
Keep accepted records and native 5.6 intact. Revalidate queued work before dispatch.

Scope includes root and Tasks developer entry points, .gitignore, developer-policy.json,
the successor and adoption documents, lifecycle history, this correction and its evidence.
Use the approved private FDFiles project folder for required artifacts.
Preserve unresolved work and verify remote bytes before pruning owned scratch.
Exclude product changes, runtime activation and hosted workflows.

| AC ID | Scenario | Local verification | Expected result |
| --- | --- | --- | --- |
| AC-01 | Developer policy | Compare FDOS bytes and Git blob, resolve entry links and manifest hashes | Exact 5.15 contract and preserved history |
| AC-02 | Workspace and archive | Check Local ignore and index, inspect external scratch, verify archive by download | Protected evidence and safe cleanup with retained work identified |
