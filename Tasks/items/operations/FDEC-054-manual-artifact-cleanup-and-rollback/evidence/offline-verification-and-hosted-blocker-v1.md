# FDEC-054 offline verification and hosted qualification blocker

Published claim base: 1adaacc31b64dd13dcea5c7be4de92bbfac97320
Developer policy: FDTasks 5.13, SHA-256 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
Repository rules: SHA-256 d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
Task definition: SHA-256 0991ef6ad8ccbb6acc91222ab2d47b2fe55918421d4e978f7359a03fa6df980d

The exact candidate payload has these SHA-256 identities.

- docs/release/rollback/cleanup.yml SHA-256 1855f5f17d7a66d2cc8b4597b8d2665228f189002b8c478b18770f55efdf5795
- docs/release/rollback/cleanup.test.cjs SHA-256 94152b2e001c9cb859bf0669d5fe770a7ebd694133f795259f39dbf0fcf008a5
- docs/release/rollback/README.md SHA-256 18bf2e650d5faa23888d0ddcd6bcc95f80f255989fa67b50bb4b9b3458ab4af7

## Local verification

- AC-01 local portion and AC-02: node --test docs/release/rollback/cleanup.test.cjs on the isolated Windows LF checkout with Node.js 24.22.1, a fixed synthetic UTC clock and mocked fetch. PASS, 7 tests each with LF and CRLF workflow source. Exact workflow header permits only manual dispatch and actions:write. The inline script is the only reachable command and makes repository Actions list and delete requests. Fixtures cover pagination before deletion, exactly ten days, older and newer timestamps, empty inventory, missing configuration, invalid UTC dates and artifact IDs, repeated pages, incomplete results, failed listing, foreign links and DELETE 204, 404 and unexpected responses. No network or credentials were used for this check.
- AC-01 runbook: PASS against FDUpdate main 08eb43300c7052902f57b722586ba7e564009e9f. Inspected the pinned FDUpdate files linked in the [rollback runbook](../../../../../docs/release/rollback/README.md) and [unified release protocol](https://github.com/fedrnv/FDUpdate/blob/08eb43300c7052902f57b722586ba7e564009e9f/docs/unified-release-protocol.md) for authority, retention, signature, exact rollback and host recovery boundaries. Checked the [GitHub Actions artifacts REST API](https://docs.github.com/en/rest/actions/artifacts) and [REST API pagination](https://docs.github.com/en/rest/using-the-rest-api/using-pagination-in-the-rest-api) for the 100-item page limit, next links, UTC response field, Actions permissions and successful DELETE 204. No release or installation was changed.
- Publication entrypoint: scripts/validate_tasks/repository.ps1 validates immutable history, graph, version requests and the hosted publication boundary. git diff --cached --check checks the exact staged candidate. The claim and source publication use normal fast-forward to main.

## Remaining acceptance

AC-01 requires an active workflow at .github/workflows/cleanup.yml. The normal repository validator currently rejects all active workflows as unreviewed and explicitly defers hosted command-graph admission to FDEC-050. The template is therefore stored in docs/release/rollback. This candidate uses no hosted test, artifact deletion, release rollback or credentials for acceptance. FDEC-054 remains Blocked pending FDEC-050 hosted workflow qualification and authorized admission of the exact cleanup command graph. Resume from refreshed authoritative main, revalidate the claim and readiness, then install the reviewed template only after the normal policy admits it. Hosted dispatch, release operations and review retain their separate authority.

Only the new isolated checkout is eligible for disposal after verified publication. Retained worktrees and previously denied cleanup paths remain outside the scope.
