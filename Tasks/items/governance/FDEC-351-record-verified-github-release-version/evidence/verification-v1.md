# FDEC-351 verified GitHub SDK release allocation

**PASS AC-01 and AC-02.** The immutable request for public GitHub SDK release
493009367 allocated sequence 190 at 0.1.0.0, with RELEASE 1, EPIC 0 and ITEM 0.
The authoritative allocation commit is 7b05833154871f85217ec4d414d31c8fef0b3d8d and its first parent is
the independently accepted request commit e1a8fdd4d28d549297f2c84012b9dbd6501e503b. The source commit
b7eed3d894b180f9e9851e8461853c4d2d4bcc49 has tree 152dea481875b0650da7db1b86c88596b390dd1a. The release tag
v0.1.0.0 and producer 93dbbe9d360fa11cb92713390ecc991c2fd5d85b match the published
GitHub receipt.

The generated event is Tasks/version-events/00000190-github-release-493009367.json with SHA-256 7c8e7acc1a1fbd358274ef5c03e10e301b98882ee4cc63d939504a6ab895acb5. It binds the
canonical request SHA-256 619a9c2458bce6d99d7e51e3828c801bd53bf93612fd75ecc61630d780142440.
The approved public readback SHA-256 is
718d23fbc41ab54299f28b26827561e065de5a6fb6976e68ff32d0546fef931b.
The release request retains the seven canonical fields and has its own request
ID. FDEC-347's original first-closure request, allocated event, and all prior
request and event bytes remain exact. The request commit added the two request
inputs and the independent review. The allocator commit touched only the new
release version event, version state, and generated history.

On elevated Windows PowerShell 5.1 with Git and curl, the dedicated command
scripts/version/New-GitHubReleaseVersionRequest.ps1 returned the exact request
and receipt after anonymous metadata, tag, and five actual downloaded-file
length and SHA-256 checks. The independent coordinator repeated the five
anonymous readbacks and accepted both records against the exact published source.
The live allocator was invoked locally using scripts/version/Publish-Version.ps1
with DisposableCheckout, expected HTTPS origin
https://github.com/fedrnv/FDEmailClassifier.git and authorized genesis
774494e0efcf07db1d97ccdfa419de26f1810cfa. Git readback independently matched
sequence, canonical tuple, parent commit, event and raw request hash.

The same publisher against an isolated local Git origin with the actual prior
ledger allocated one RELEASE event, then replayed that exact history offline
with zero allocations. The fixture request source was
c12546a8546a9c34e582f3991d13864c39dbd9d6 and the result and replay revision was
9b630a61bedcb0c4e216607e88c09be93ce350c1. The shared validator rejected an
unauthorized request path, a noncanonical extra field, mismatched verification
references, absent first-parent authority, a mismatched asset, duplicate global
request identity and an unauthorized major transition. The existing
scripts/version/Test-VersionPublication.ps1 passed item and Epic allocation,
first-parent ordering, concurrent refresh, idempotent reclosure and failure
checks. The older scripts/validate_tasks/test-epic-closure.ps1 stops on its
synthetic FDEC-901 missing creation timestamp. The same failure was reproduced
from the exact pre-correction baseline 69385918eccfb79edf189a40d0ec8552ba23cb4e.

The public asset downloads used by the verifier were removed at command
completion. The linked local publisher fixture checkout was removed after Git
readback. The policy-rejected disposable baseline and superseded fixture
directories are retained locally and excluded from this publication. Existing
GitHub package, tag and release contents are preserved.
