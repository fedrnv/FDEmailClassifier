---
schema: fdtasks-event/v3
event_id: 3c85ce21-8802-4e51-95a0-70b6a934c649
task_id: FDEC-026
event_type: status-changed
created_at: 2026-12-02T18:32:00.000Z
actor: codex
owner: codex
base_revision: "4ab61773e148c6b42722f08e4a809c34efadf1f2"
server_revision: null
task_sha256: "3ee31d0a1fefa754ad322ebc36de7b2c75eb1bfffe11a5785f0e75ed931b1fdc"
policy_sha256: "b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8"
---

Blocked -> InProgress. Resume the same owner's D004 software work under the
owner-authorized parallel scheduling exception. Bind the evaluated descriptor
introduced by FDEC-024 to the owned model session, rather than accepting a
descriptor on each queued request. Extend the existing direct inference scope
to the minimal model fixture updates and synthetic runtime tests needed for
that interface. No public admission constructor or actual authorization is
introduced; model rights, D003 and formal D004 acceptance remain gated.

Revalidated current owner, task, rules, published source and D004 scheduling.
AC-01: use a synthetic model and descriptor to verify that an owned session
keeps its descriptor across requests while preserving queue and cancellation
behavior. AC-02: verify safe rejection of incompatible input and inability of
callers to replace the session descriptor. Run focused local runtime and
classifier boundary checks, formatting and diff checks on Windows. The
recorded native timing limitation is not cleared by these synthetic checks.
