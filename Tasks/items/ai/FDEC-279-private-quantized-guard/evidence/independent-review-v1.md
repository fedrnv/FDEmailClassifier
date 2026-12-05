# FDEC-279 independent technical review

A separate agent session reviewed the proposed private diagnostic scope and the
build-time qualification design in the same shared workspace. The reviewer is
independent of this implementation turn but is not an independent organization
or legal adviser. No concrete prohibition on the bounded private synthetic tests
was identified. The reviewer emphasized that the separately built artifact
extends its own exact guard identities and does not qualify the default build,
real-mail processing, the models' accuracy or any release.

The initial implementation failed to verify input and target ownership and parent
directory trust, and Cargo's ordinary mtime cache could skip revalidation. The
candidate was changed to check effective UID, protected directory chains,
permissions, hard links and no-follow opens, to bind output to the private target,
and to force every private Cargo build to rerun those checks. A local Cargo probe
and the task's cache tests cover that behavior. The reviewer then identified
potential FIFO hangs and an early-failing test setup; nonblocking opens and
separate FIFO cases were added and test output moved inside the target. A later
review of the cache test identified a missing successful private rebuild after
restoring target permissions; that check was added before execution.

The reviewer also found that the direct native test initially relied on the
process umask for its temporary directory, potentially exposing private digest
filenames. The test now creates a mode-0700 directory and cleans it on ordinary
unwind. The separate `test_guard_matrix.sh` executes that ignored test.

After these corrections, the reviewer found no additional concrete blocker under
the documented trusted-build-operator boundary. Directory checks are path based,
not an atomic dirfd walk: a concurrent actor with the same trusted UID or root is
within that boundary. Actual functional, cache and model tests are recorded in
`verification-v1.md`; the reviewer did not execute those tests. The scoped
rights assessment remains engineering review, not a legal determination.
