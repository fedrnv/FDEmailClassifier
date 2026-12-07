# FDEC-313 case-runner boundary review

An independent read-only review compared the FDEC-302 private runner with the
FDEC-313 diagnostic probe. The four required independent modes are `small`
(adaptive, 24 short inputs), `large` (fixed 2048, the same short inputs),
`adaptive` (adaptive long input) and `long` (fixed 2048, the same long input).
Each needs an isolated case directory, exact pinned private binary, private
corpus copy, before/after source and guard verification, and terminal and
resource evidence. Protected results and individual traces remain private.

The FDEC-302 runner cannot be copied unchanged: its child timeout is 3300 s,
whereas the current preparation controller has a 1800 s unit limit. The case
controller must set coherent explicit limits that cover its own verification,
startup, request and teardown work, and retain partially written JSONL/logs
with an accurate timeout or failure status. A recorded failure is not a full
case or an unrun request. The existing FDEC-313 accounting and trace parsers
must be bound to exact case inputs, actual binary and terminal/resource proof.
Full role completion and fallback-aware wire comparison remain distinct.

This review did not execute a selected case or establish correctness of an
unimplemented runner. The precise case budgets and runner remain to be
implemented and independently verified before selected-model inference.
