# Development contract

Read the complete [FDTasks 5.13 lifecycle](Tasks/tasks_file_structure_v5_13.md),
[adoption and native qualification boundary](Tasks/FDTasks_5_13_ADOPTION.md),
[repository rules](REPOSITORY_RULES.md) and applicable path rules before
selecting, claiming, resuming or closing a task. The
[developer policy manifest](Tasks/developer-policy.json) pins the current sources.

Use the repository task records for bounded scope, current ownership, acceptance criteria and local verification.

Run the [D006 local integration gate](docs/verification/d006-service-gate.md)
to verify the optional service, HTTP example and Docker deployment on one candidate.

Run the [D007 local integration gate](docs/verification/d007-security-privacy-gate.md)
to verify the security, privacy, compatibility and source-package boundaries.

Run the [D008 local integration gate](docs/verification/d008-distribution-gate.md)
to verify the manual build, signed distribution, cleanup and ledger boundaries.
