---
schema: fdtasks-event/v3
event_id: 0c1c66e5-20a7-4237-b008-bcd5ee45ef61
task_id: FDEC-026
event_type: status-changed
created_at: 2026-12-02T22:27:57.236Z
actor: codex
owner: codex
base_revision: "2c6e758cbb906d519e2ea51563d96c871aa0d395"
server_revision: null
task_sha256: "3ee31d0a1fefa754ad322ebc36de7b2c75eb1bfffe11a5785f0e75ed931b1fdc"
policy_sha256: "b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8"
---

InProgress -> Blocked. A complete synthetic selected-registry bundle now
passes through three protected Windows handles into the selected native CPU
runtime, with invalid input rejected and resources released. Evidence:
`evidence/windows-selected-registry-runtime-v1.md`, SHA-256
`a5eb4e6eb70a7832f23b8fbdd324a98d2201f2fd05b2aaca89aadb8388eac391`.
Only the random-weight technical model and synthetic metadata were used. D003,
actual-model admission, supported public interface, FDFiles integration and
release remain open.

In a new task-scoped turn refresh both project states and assess the next
available work on the FDFiles integration boundary. The FDS-2006 and FDS-2008
tasks explicitly remain blocked until a supported local interface and admitted
model exist. Review FDEC-030 and its D005 scheduling/dependency requirements;
the existing owner exception covers D003/D004 software, not an inferred D005
exception. Preserve private inputs and do not activate Distil or real mail.
