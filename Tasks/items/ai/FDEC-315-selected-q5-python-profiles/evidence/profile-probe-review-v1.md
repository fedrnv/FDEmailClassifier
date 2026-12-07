# FDEC-315 profile-probe review checkpoint

An independent read-only agent reviewed the preliminary Python probe and
identified three issues before selected inference. An arbitrary
`ClassificationError` does not identify a tokenizer-guard rejection; a valid
schema and rechecked result do not establish that each requested provider
completed without fallback; and path-based imports do not authenticate the
wheel or probe modules. A protected launcher must bind the actual installed
extension and helper identities and verify isolation and inputs before use.

The probe was changed to record a default-wheel classification error as
`rejected_unattributed`, not proven guard denial, and to explicitly record the
unrun request tail after a selected-case classification error. It checks the
isolated unit and retained input chain before importing the installed wheel and
rechecks the retained inputs after the case. Its result field reports a strict
schema and same-worker recheck, not proof of provider completion or absence of
fallback. Separate evidence is still necessary to establish the required
guard-denial and per-role paths. The selected probe has not been run.

The reviewer shares this workspace and did not execute the probe or validate
its subsequent changes. Synthetic observations use a publicly documented
test vector and cannot serve as current real-use authority.
