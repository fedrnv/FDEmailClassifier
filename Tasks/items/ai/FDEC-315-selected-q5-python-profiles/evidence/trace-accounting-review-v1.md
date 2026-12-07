# FDEC-315 diagnostic trace accounting review

An independent read-only agent reviewed the task-scoped trace accounting and
identified potential false guard-denial and full-path results, unaccounted
partial tails, lost fallback observations across adaptive retry, and extra or
truncated telemetry after a complete prefix. The implementation and synthetic
tests were changed to require matching singleton denial and result, ordered
native-entry sequences for a full path, explicit incomplete/unconfirmed
accounting, and fallback counting across both phases. Extra or truncated
telemetry after an apparently complete run removes its completion claim.

The agent reviewed the subsequent changes and found no obvious remaining
blocking false positive in those changes. It did not run the tests or selected
model. Local Windows and Linux synthetic trace tests passed. These checks rely
on the caller authenticating the private trace and result records; native FFI
entry markers do not by themselves prove that `llama_decode` completed.
