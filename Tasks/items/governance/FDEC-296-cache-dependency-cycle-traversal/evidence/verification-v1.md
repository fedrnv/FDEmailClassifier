# FDEC-296 dependency-cycle traversal verification

## Candidate and boundary

Published claim `c704edd` is the candidate base. The owner-adopted developer
policy is FDTasks 5.7, SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`;
native admission retains its actually qualified 5.6 boundary.

The repository projection checks missing dependencies before invoking the
graph check. The new invocation-local, case-insensitive completed-node cache
is populated only after every descendant passes. The active stack check comes
first, preserving cycle errors. Nothing is cached across invocations. No
accepted record, task authority, admission rule or product gate is changed.
Recursion and path copying remain, so this does not assert a strict linear
bound for all graph shapes. Git and source-state work remain separate costs.

## Local checks

On Windows PowerShell, `powershell -NoProfile -File
scripts/validate_tasks/test-dependency-cycles.ps1` passed:

* A 37-node shared diamond expanded each node once with no pipeline output.
  On a 17-node diamond the original traversal expanded 1,515 nodes versus 17
  for the candidate, counted through dependency accesses rather than timing.
* Self, case-insensitive self, disconnected and shared-edge cycles, repeated
  edges and shared acyclic branches produced the same result and cycle error
  as the original traversal. A changed graph was checked afresh on subsequent
  calls, including a cycle and its repair. One hundred fixed-seed six-node
  graphs also matched the original traversal.

The actual `scripts/validate_tasks/repository.ps1 -Root <repository> -AsObject`
returned exactly one hashtable with 176 records, S001 and D003 Active, FDEC-295
Done and FDEC-296 InProgress. The candidate projection took 36.038 seconds on
this machine. Previous projections took many minutes; no controlled paired
wall-clock benchmark or general percentage improvement is claimed.

The existing dependency-amendment test initially failed because it expected
the current FDEC-016 trainer status to remain `Blocked`, although later accepted
history made it Done following the owner's CUDA decision. The fixture now
compares that status with the current accepted projection, and preserves the
specific historical `Blocked` assertion at the amendment cutoff, the exact
amended dependencies, completed prerequisite and nonterminal target. A
separate targeted projection confirmed the historical trainer was Blocked,
the current trainer and export prerequisite are Done, and the handoff is
nonterminal. This is a test-fixture correction, not a change to history or a
CUDA requirement.

After correcting that stale fixture assumption, `powershell -NoProfile -File
scripts/validate_tasks/test-dependency-amendments.ps1` passed the exact amended
graph and historical snapshots, all five native admission denials for an
unfinished governing dependency, rejection of a missing governing contract,
25 negative amendment cases including missing dependencies and a cycle through
the D003 gate, and a final ordinary repository projection. The running test
had parsed the fixture before the additional historical trainer, completed
prerequisite and nonterminal assertions were added; the separate targeted
projection described above checked those additional assertions. The test
exited successfully and no `fdec-deps-*` fixture remained in the temp folder.

An independent agent reviewed the implementation and test change in the same
workspace and ran the direct test; it identified no cycle, scoping or output
contract defect. This is a same-environment review, not external assurance.
No model, dataset, real mail, secret, release, integration or hosted test was
used. The regression creates and removes only its validated disposable clone
under the system temporary directory.
