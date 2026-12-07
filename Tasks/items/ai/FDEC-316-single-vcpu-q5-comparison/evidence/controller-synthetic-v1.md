# FDEC-316 one-vCPU controller synthetic verification

At published source `bfc7c77`, the task-scoped probe, bootstrap, recount and
controller were checked with synthetic fixtures. Windows `python -B -m
unittest -v test_case_supervisor.py test_case_recount.py test_profile_probe.py
test_profile_bootstrap.py` passed 21 tests and skipped four POSIX-only tests.
The same eight script and test files were transferred to the authorized Linux
VPS in an archive with SHA-256
`8bf728dae61631291f7c9f2004d52a89bd78706b67298120f41e7db25f882394`; the
transferred hash and all eight local files against the published Git source
matched. Linux `python3 -I -B -m unittest discover -s <private test directory>
-p 'test_*.py'` passed all 25 tests without skips. A prior Windows fixture
failed because the temporary path was not resolved; correcting that fixture
produced the reported pass. No selected-model inference was used in these tests.

A separate read-only reviewer examined the scope, input/corpus bindings,
resource snapshots, exact wheel and helper checks, cache isolation, live-gate
requirements, case ordering, empty-cgroup checks and partial-failure accounting.
Its findings led to corrections before this candidate: an isolated empty Python
bytecode prefix, cgroup quiescence checks, trace-only labels for unvalidated
partial results, explicit incomplete/missing trace states and preservation of
available nonterminal resource observations. The reviewer found no remaining
specific blocker in the corrected pieces. It shares the workspace and did not
run the selected model or independently audit the private input contents.

An actual systemd synthetic gate and ordinary-wheel denial remain required
before selected inference. The retained root host is trusted; the quiescence
check is a snapshot, not an inter-process lock against another authorized root
operator starting a competing series after that check. The new fallback
accounting preserves the active marker and does not silently rerun a failed
case. These checks do not establish model accuracy, current real-mail rights,
production capacity, model distribution permission or release readiness.
