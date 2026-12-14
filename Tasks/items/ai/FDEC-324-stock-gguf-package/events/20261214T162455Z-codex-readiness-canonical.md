---
schema: fdtasks-event/v3
event_id: 8e8bc1d9-e334-495a-bb02-8a40927207fe
task_id: FDEC-324
event_type: readiness-accepted
created_at: 2026-12-14T16:24:55Z
actor: codex
owner: codex
base_revision: "b308ee048adcbeb09e542e1e828122781c17d824"
server_revision: null
task_sha256: 56c2e231391fc27ae66431bb95b5314bb3184daf2147233f881cab35b857afbd
policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
readiness_file: evidence/readiness-resume-v1.json
readiness_sha256: 0463d55c5f8b8d69185e4d63d85fa60ba934b5a66e2c6b4992a3937a6ae849e2
---

Bind the published resume readiness to its canonical Git blob. The earlier
event records the pre-staging CRLF digest a4d6d5c0cd2172034ac6c5fd4e99f9389fe715e72869855036c6adba476ef794.
Git staging normalized the readiness JSON to LF. This event binds the exact
published bytes and revalidates the same owner, feasibility and accepted
verification matrix. The published InProgress transition remains effective.
