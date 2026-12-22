---
schema: fdtasks-event/v3
event_id: 9cd4dafd-a5b0-4da6-b642-6e742d10c32d
task_id: FDEC-343
event_type: scope-amended
created_at: 2026-12-22T07:06:15Z
actor: codex
owner: codex
base_revision: 896718f65449f15c60c9ed7855bdcfdb5c0392b7
server_revision: null
task_sha256: d1746661731356f815ceff1447942d061baf6f285c7c32193adc3f9a5a954e7c
policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
repository_rules_sha256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
---

The operator confirmed the deployed FDUpdate repository fdemailclassifier is
public, publication_access is repository, the publishing key is active, and
fdemailclassifier/sdk/linux/x86_64 is allowed. The deployed workflow binding
is absent and artifact attestation is optional. The operator approved proceeding
without artifact attestation under the current repository policy for the
first Linux x86_64 SDK 0.1.0, using validation-release-key at
https://update.fedrv.de.

This SDK-specific authorization accepts repository-mode server authority in
place of bound_targets and server-side exact workflow binding. Keep exact
GitHub workflow_dispatch, repository, main ref, workflow ref, environment,
approved source and manifest digest, and signed SDK artifact guards. Keep
the existing helper's plan and artifact publication contract, GitHub OIDC,
and detached signature verification. Install only the exact independently
reviewed candidate under separate activation authority. Repository mode
grants broader server target authority; this approval covers one exact SDK
only. A live release dispatch belongs to the separately authorized FDEC-344.
