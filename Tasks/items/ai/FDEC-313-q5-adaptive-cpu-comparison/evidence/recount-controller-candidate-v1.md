# FDEC-313 recount controller candidate

The private recount controller and service were independently reviewed
read-only, and 38 local synthetic checks passed, including fail-closed handling
of a failed stage, a missing receipt, a foreign live invocation and occupied
or uncertain prior cgroups. The existing lifecycle controls also cover
recovery after a proof is written. The host controller checks the five prior
units and their proofs before recount and again during reconciliation; the
isolated worker checks retained case data and prior cgroups before and after
its own recount. The single long-case outcomes remain private.

The transferred candidate is pinned by public code-manifest SHA-256
`8f37de7a276d57c43bf9e5f9d37e6d86e5c55f982ae2c95b9f092d12bfea4ec2`,
controller SHA-256
`b5313c881d24be5792518daf62e6d12a5bc658adff8fcc87c23bf1577bb0bd9b`,
and entry-script SHA-256
`e294b7c9c5ac8e29798c1be73d5a2adf351f36e52a4fef610709f6abfa8c6b10`.
Those pins identify code only. The candidate has not yet run its separate
synthetic VPS qualification or a recount; all selected comparison stages must
be reconciled before the private recount can be released.

An independent read-only VPS check confirmed the three pins, exact 34-file
inventory, every file digest and private file permissions; it did not start a
unit or change the active comparison.
