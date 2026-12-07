# Capped controller review before selected execution

An independent reviewer inspected the controller, worker, isolation controls and
entry script at `b5ef5c5`. Synthetic control tests cover live limits, process
identity, preserved failure and interrupted reconciliation; 15 local tests and
the shell syntax check passed. The review found no further concrete defect
preventing the synthetic preflight.

A killed process can lose unflushed output and the cgroup can disappear before
the final memory counters are read. In that case the saved samples are earlier
observations, not final counters; absent data remains unknown. The controller
retains the intent and unit, does not report success, and prevents another case
until a separate protected postcheck and explicit reconciliation. The original
case will not be rerun. This limitation is accepted for the bounded measurement;
it is not evidence that an OOM or pressure did or did not occur.

Recovery from a selected-stage failure is not implemented by this version.
It must be implemented and independently checked before any blocked next case;
it must preserve the original code and evidence and run no repeated inference.

## Linux synthetic controls and preflight

The 15 tests also passed with the pinned Python on the authorized Linux VPS.
Two initial invocations failed because the separate synthetic test fixture and
then its helper were absent from the transferred test path; after transferring
those retained test files and adding the retained code to the test path, all
15 passed. Neither failed invocation ran a model. The isolated preflight was
released after its live limits and identity were checked and was reconciled
successfully. It did not load a model or read the invented case inputs.

## In-progress checkpoint

The short selected case was released once under the 3 GiB limit. Its unit was
still running during the initial input-verification phase at this checkpoint;
its observed cgroup peak had reached the configured limit. This is not a
completed case or an OOM determination. The intent and gate remain in place.
Reconcile the same unit before any long case. Never launch the short case again.
