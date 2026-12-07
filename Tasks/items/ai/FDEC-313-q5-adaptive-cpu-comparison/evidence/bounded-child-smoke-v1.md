# FDEC-313 bounded child smoke

Published `805de29` supplies the child runner and synthetic Linux smoke. An
independent review found and prompted corrections for a spawn/cleanup gap,
late completion, a double-reap race, and a smoke that had not required an
actual kill. Local synthetic tests cover those paths. The original smoke
candidate archive was transferred but never executed; the changed candidate was
packaged and run separately. No prior result was overwritten.

The final archive, smoke script and runner SHA-256 values were respectively
`41b07c1ce270f74f55bdfba6afa7d0b82dcbfa06c04c8d63e8157306b034a92a`,
`ff930c09518d0882d21204f987d53e0a94ba3ea1079cdc71553072cd6dc1f05a`, and
`274fece871f6aa79eda39d252394f3af1a5a71ae06267e22ae9b44947f1fa14a`.
The pinned Python interpreter and script identities were checked before the
isolated `fdec313-bounded-child-smoke-v1` unit started. On the authorized VPS,
the unit recorded one synthetic success, one nonzero exit and one timed-out
child actually terminated by SIGKILL with its exact partial log retained.
It exited successfully with an empty cgroup. The unit invocation ID was
`afb49bc1dd8b4a789946dfd2e549f59b` and its summary SHA-256 was
`5634eaa7bd69b7d320a15013c822f749283fec0b2ee501b4b736d736f2c2f641`.

`wait4` accounts for the child leader, not every descendant. Future callers
must enforce an outer systemd deadline, check the entire unit cgroup and
preserve incomplete evidence. This smoke used no model or real mail; it is not
a completed case runner or a selected-model measurement.
