---
schema: fdtasks-event/v3
event_id: cfbf0ff3-afc2-421e-919a-65e1b57fe267
task_id: FDEC-087
event_type: status-changed
created_at: 2026-12-01T18:16:59.620Z
actor: codex
base_revision: "2063dbec7014da778cabcb2fccea1e1f17d59152"
server_revision: null
---

Blocked -> Blocked. Read-only signed-metadata analysis is recorded in
`evidence/terminal-training-consent-scope-v1.md`, SHA-256
`ab21495c2e7c34abbe18ed3e12b076b759f039a27ebde0b1f8e4faa7c7389543`.
All 1,950 training and 330 validation assignments from the distinct terminal
checkpoint have matching, eligible revision-10 grants; the 150 absent records
are its historical test partition. This comparison does not replay admission.
The final evaluated classifier instead uses two earlier selected providers;
its signed manifest binds the selection but its dataset manifest provides only
aggregate source and training counts, not per-record identities.

Next: determine from the owner's already authorized materials whether the
selected providers' authenticated exact source, split, review and consent
lineage is available and can be verified under current rights. Do not silently
substitute the terminal checkpoint or treat aggregate counts as admission. The
original revision-2 handoff remains blocked as previously recorded. No model or
dataset publication, FDFiles activation, additional inference or task closure
is implied.
