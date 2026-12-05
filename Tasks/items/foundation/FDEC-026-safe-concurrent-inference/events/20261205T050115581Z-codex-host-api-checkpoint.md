---
schema: fdtasks-event/v3
event_id: 323cfa16-86a4-4bba-9cb8-87b70a839bbf
task_id: FDEC-026
event_type: status-changed
created_at: 2026-12-05T05:01:15.581Z
actor: codex
owner: codex
base_revision: "30e4d89357b9d7c424498e1c84bb928f9bdc612a"
server_revision: null
task_sha256: "3ee31d0a1fefa754ad322ebc36de7b2c75eb1bfffe11a5785f0e75ed931b1fdc"
policy_sha256: "b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8"
---

InProgress -> Blocked. Published the host-controlled selected CPU worker
constructor in 30e4d89357b9d7c424498e1c84bb928f9bdc612a. Evidence `evidence/host-controlled-runtime-v1.md`,
SHA-256 `2a676720c7d403c5f1200bdfc15783015a982d0e1e8dc88516c18d416831aff9`. Windows and Linux native CPU tests and ordinary checks passed
with synthetic inputs. The host independently owns trust, rights, current
status and rollback; a caller-selected issuer is not an independent authority.
Actual fork is unqualified. FDEC-026 closure remains outside the approved D004
software overlap while D003 remains open.

In a fresh task-scoped turn refresh both repositories, revalidate and resume
FDEC-032 under its published owner and approved software overlap. Connect
`PreliminaryNativeBundle` to `SelectedRuntime::start_host_controlled` through
an exclusive one-time Python consume, retaining the exact candidate's
process-wide permit until worker teardown and across startup timeout. Reject
live observation aliases or otherwise preserve their lifetime; guard PID/fork,
GIL, failure and concurrent consume paths. Exercise real CPU loading on the
public random technical fixture plus signed negative cases; restore the ordinary
wheel. Do not equate caller-supplied signatures with rights, process real mail,
use trained weights, test CUDA, deploy or release. Then connect FDFiles host
configuration in its authorized task. Preserve denied cleanup targets.
