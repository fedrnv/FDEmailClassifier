---
schema: fdtasks-spec/v3
id: FDEC-328
title: "Correct the REST dependency admission baseline"
type: Correction
area: governance
component: dependency-admission
epic_id: FDEC-EPIC-S001
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-14T20:09:19Z
created_by: codex
atomicity:
  outcomes: ["Establish the exact dependency baseline needed to reassess the retained FDEC-036 REST candidate."]
  packets: ["Update the scoped dependency license exception and shared input-parser pins and verify both against the same candidate graph."]
  independent_acceptance: false
  boundary_reason: "Either failure alone keeps the exact REST graph inadmissible."
---

# FDEC-328 - Correct the REST dependency admission baseline

The owner-authorized manual FDTasks 5.13 correction follows FDEC-258's
exact-license exception precedent. Baseline bfbe7144714e1f0dc98d9f764f688f7bcca7d921. The published FDEC-036
dependency admission checkpoint binds evidence SHA-256
01129b5f79ab26a87f27c998c80c3770b731257b50c261060cfccb9b0072a4f2
and retained patch SHA-256
b0076b2c9a7359989c506121a31ca719fc0f57825dfd3d83e5dde5e61af232d3.

Change only deny.toml, root Cargo.lock, crates/core/Cargo.toml,
crates/ffi/Cargo.toml, bindings/python/Cargo.toml and its Cargo.lock,
the direct audit documentation, notices and exact-exception fixture,
and this correction's task records. Allow only matchit@0.8.4 BSD-3-Clause
and preserve both upstream terms. Replace affected input-parser versions
with serde family 1.0.230 and serde_json 1.0.157 or the earliest verified
compatible safe replacement. Document applicability of the preexisting
dalek finding for pinned stable configurations. Preserve the advisory
policy, frozen historical inputs, ABI, wire contracts and retained FDEC-036
publication boundary. No release, model/data use or distribution approval
is conferred. FDEC-047 remains separate.

| AC ID | Scenario | Local verification | Environment and expected result |
| --- | --- | --- | --- |
| AC-01 | Exact matchit admission | Official Cargo-deny 0.22.3 license checks on the root, Python and disposable REST graphs; python docs/api/test-license-exceptions.py; archive and notice hash checks | Allow exact published matchit 0.8.4, reject other versions and packages, preserve verified license notices. |
| AC-02 | Locked parser refresh and compatibility | Inspect locked graphs and archive checksums, cargo deny --locked check advisories for root, Python and REST, focused core/FFI and synthetic loopback service tests, locked Python binding check | The three serde_json findings clear; record every residual finding and its evidenced configuration boundary. Preserve public interfaces and frozen history, and remove only owned disposable scratch. |
