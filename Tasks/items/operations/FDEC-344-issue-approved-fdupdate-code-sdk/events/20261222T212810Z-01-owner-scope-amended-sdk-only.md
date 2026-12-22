---
schema: fdtasks-event/v3
event_id: d064ec19-22d5-4385-9e41-55b2bfa6dc0c
task_id: FDEC-344
event_type: scope-amended
created_at: 2026-12-22T21:28:10Z
actor: owner
owner: codex
base_revision: f2790bef97f70ba143e3fa46366633945934fa50
server_revision: null
task_sha256: 4c2c6cb18b5dde8165fb99f7b1ee1ddf12eb232b08808e090a515973337a4454
policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
repository_rules_sha256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
acceptance_file: evidence/sdk-only-acceptance-amendment-v1.json
acceptance_sha256: c5e0c8d08471d394cd0d8e2899282ef312c519431fac758b91bd58201cfe166e
---

The owner was asked whether to limit the current release to SDK and model
and leave CLI and server as separate products for a future release. The
owner answered, “Да, текущий выпуск ограничить SDK и моделью” (“Yes, limit
the current release to the SDK and model”).

FDEC-344's complete current-release outcome is verification of the already
issued FDUpdate binary SDK 0.1.0 for Linux x86_64, including its SDK libraries,
headers and license notices. CLI, server, and any package beyond that exact
approved SDK inventory are outside this item's amended current-release scope.
Future CLI or server products require their own accepted scope, qualification
and artifact-specific authority. Model issuance is tracked independently by
FDEC-346, which remains blocked pending FDU-295. This owner decision authorizes
the FDEC-344 scope amendment and record closure after verification and review.
It grants no new artifact dispatch, FDUpdate change, deployment or issuance.
The bound amendment narrows AC-01 and the existing AC-02 remains effective.
