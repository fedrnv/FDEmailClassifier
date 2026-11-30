---
schema: fdtasks-event/v3
event_id: 6d4cb1e2-3507-422e-be2b-6ff2f7eda261
task_id: FDEC-016
event_type: scope-amended
created_at: 2026-11-30T18:13:16.278Z
actor: codex-recording-explicit-project-owner-instruction
base_revision: "5fd9488c81b1bd62ed429e132997e724e0b2a8f0"
server_revision: null
acceptance_file: evidence/v1-0-cpu-acceptance-amendment.json
acceptance_sha256: 88b8d8ab464a1d7ad6aed4afe9f9d735dcc395551ef225443862d056312abfda
---

The owner explicitly directs removal of CUDA testing from version 1.0 and requests integration into FDFiles for real-system verification. The amended first criterion limits this task's 1.0 evidence to the existing numerical CPU fixture and checkpoint replay. This changes neither the production trainer into a CPU-capable trainer nor the recorded result of earlier GPU attempts. CUDA and QLoRA GPU behavior remain unverified and are excluded from the 1.0 acceptance and supported claims. The invalid-input criterion, data rights, privacy, model validation, release integrity and Epic gate/review remain binding. Fresh readiness and verified closure are required before any status change to Done.
