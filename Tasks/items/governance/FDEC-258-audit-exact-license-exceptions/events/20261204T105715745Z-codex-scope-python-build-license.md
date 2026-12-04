---
schema: fdtasks-event/v3
event_id: c99cf714-5081-4cae-8595-b58f126afa45
task_id: FDEC-258
event_type: scope-amended
created_at: 2026-12-04T10:57:15.745Z
actor: codex
base_revision: "e68554a03fb70b855b5ec91efcc2c57fa47048c9"
server_revision: null
acceptance_file: evidence/acceptance-python-build-license-v1.json
acceptance_sha256: 40ff7a591c4f198af5f5003c5b5b49e16f2dedcc9104bcb9982af85575edcfd0
---

The first root graph license check passed with the four exact BSD exceptions, but the separately required Python graph check rejected its existing build dependency target-lexicon 0.12.16 with Apache-2.0 WITH LLVM-exception. Its cached registry archive matches the Python lockfile and its bundled license matches the archive. Extend this same exact-package policy correction to that one additional package and license expression; preserve the global allowlist, all unrelated versions and packages, and the full-audit/distribution boundaries. Audit its actual terms before permitting the exact exception. Record the initial failure and rerun affected checks after the amended candidate is ready.
