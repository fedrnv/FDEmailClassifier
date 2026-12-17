---
schema: fdtasks-spec/v3
id: FDEC-331
title: "Admit a reduced topic artifact by exact identity"
type: Task
area: ai
component: topics-only-local-package
epic_id: FDEC-EPIC-D014
size: medium
initial_priority: P1
initial_status: Planned
initial_dependencies: []
created_at: 2026-12-17T19:54:02Z
created_by: "owner-requested mail integration Goal"
atomicity:
  outcomes: ["Verify and admit the topic GGUF and canonical evaluated-prompt pair as a distinct typed local candidate."]
  packets: ["Deliver this outcome and verify its directly affected boundaries locally."]
  independent_acceptance: false
  boundary_reason: "The result and its failure and identity contracts are verified together."
---

# FDEC-331 Admit a reduced topic artifact by exact identity

Define a versioned, closed manifest and preparation path for one topic model
and its exact evaluated prompt. Bind declared sizes, content digests, canonical
prompt, original provider identity and language to the candidate and a signed
use decision for that scope. Reuse protected snapshot loading and the current
status and revocation checks. The new identity must be distinct from the full
selected package. Reject wrong-role or wrong-scope grants, missing or tampered
payloads, extra manifest roles, and symlink or path traversal inputs. Avoid
reads of any omitted roles. Existing full-candidate behavior stays compatible.

| ID | Scenario and expected result |
| --- | --- |
| AC-01 | A synthetic signed topic-only manifest with just two verified runtime payloads prepares within configured caps. The test cache contains no other model roles. |
| AC-02 | Altered bytes, canonical prompt or language, stale/revoked/wrong-scope grants, an extra manifest role, or an invalid path fail before admitting a candidate. |
| AC-03 | Existing full selected-candidate fixtures still verify under the existing contract. |

Refresh authoritative main and use exact source, policy, environment and
acceptance evidence for the published claim when dependency-ready. Keep
model payloads, private keys, live mail, deployment and hosted acceptance
outside this task. Planning source `751eff23472724bf6aad22156c215642a4286628`.
