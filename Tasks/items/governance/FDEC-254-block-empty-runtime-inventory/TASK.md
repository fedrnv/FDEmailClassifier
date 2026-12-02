---
schema: fdtasks-spec/v3
id: FDEC-254
title: "Block distribution with an empty Rust dependency inventory"
type: Bug
area: governance
component: source-distribution-governance
epic_id: FDEC-EPIC-S002
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-02T23:15:00.000Z
created_by: codex
atomicity:
  outcomes: ["Prevent an empty historical Rust dependency inventory from being represented as a valid distribution inventory when Cargo.toml exists."]
  packets: ["Correct the distribution check and its historical baseline documentation, with focused boundary tests."]
  independent_acceptance: false
  boundary_reason: "The distribution check and its explanation jointly prevent the same misleading empty-inventory state."
---

# FDEC-254 ? Block distribution with an empty Rust dependency inventory

## Goal and source baseline

At published source `caa0aec7bfb09643b34d5fb38d3e595f80c945dd`, the original
source governance validator and inventory from the closed foundation work still
allow an empty `runtime_dependencies` list even though Cargo.toml now exists.
The old inventory document describes its historical baseline as if still current.
Prevent this one misleading distribution state; this is isolated maintenance of
the existing cross-project source governance control, not the later FDEC-047
SBOM, complete license/security review, reproducibility assessment or release.

## Scope and boundaries

Only `docs/legal/THIRD_PARTY.md`, `docs/legal/verify-governance.ps1`, directly
necessary focused synthetic tests under `docs/legal/`, and this task's records.
Do not approve any license, change the existing inventory, redistribute materials,
use private data, or alter existing model and release gates. Preserve the old
foundation baseline as historical fact. A nonempty list does not itself establish
a complete or approved dependency inventory.

## Failure and recovery

For distribution, presence of Cargo.toml together with a missing or empty runtime
dependency list must explicitly reject before any optional external license tool.
Without Cargo.toml, existing baseline checks remain unchanged. Other unresolved
materials remain independently blocking. Source inputs must not be modified.

## Acceptance matrix

| AC ID | Scenario | Local verification | Fixture/environment | Expected |
| --- | --- | --- | --- | --- |
| AC-01 | A source package has Cargo.toml but no inventoried runtime dependencies. | `powershell -NoProfile -File docs/legal/test-runtime-inventory.ps1` | Isolated synthetic Windows fixture with empty and missing lists | Distribution rejects before cargo execution and preserves fixture input. |
| AC-02 | Foundation baseline without Cargo.toml and nonempty list without a lockfile. | Same focused command | Isolated synthetic fixture | Existing baseline passes; nonempty list without lockfile rejects. |
| AC-03 | Current historical documentation. | Review source diff and focused check | Current checkout | Historical baseline is identified as such; no license audit or release approval is claimed. |

Record exact source/policy, commands, results, limitations and cleanup. Full
license review and FDEC-047 remain open; this task cannot authorize release.
