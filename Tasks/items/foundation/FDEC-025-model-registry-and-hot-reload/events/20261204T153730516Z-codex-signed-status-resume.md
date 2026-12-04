---
schema: fdtasks-event/v3
event_id: 7ebb570c-daa9-4b88-9378-81b0107fe4f5
task_id: FDEC-025
event_type: status-changed
created_at: 2026-12-04T15:37:30.516Z
actor: codex
owner: codex
base_revision: "11f2c8d559eaedf6b903ecd1417b55cd66719df6"
server_revision: null
task_sha256: "f4991a8d703bbba676f87df35e423577348fd9fec676eb7986a6ae0524e37737"
policy_sha256: "b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8"
---

Blocked -> InProgress. Resume the published codex owner claim under the
approved D004 software overlap to authenticate signed status independently and
observe its bounded in-process revision ordering. Native 5.6 resume admission
passed with evidence/readiness-signed-status-resume-v1.json, SHA-256 7356fdc76734891c009759c80d34403c4b09a7486ee716537b4fb625365b2ce6.
Only synthetic keys and records are in scope. Real admission, mail, trained
weights, CUDA and release remain separately gated.
