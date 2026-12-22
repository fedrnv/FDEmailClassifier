# SDK 0.1.0 dispatch attempt 1

The owner-authorized workflow ran once from authoritative main commit
`84c1e1a52e3fb1d1c5a7f99f31d4cc96f109f6c4`.
The GitHub workflow was `463529246`, run `50999294640` attempt 1,
job `157448252150` on GitHub-hosted Ubuntu. The coordinator verified
the exact protected source and manifest approvals and 11 protected pins
before dispatch. The source approval, checkout, signed SDK staging
artifact resolution and exact ZIP download steps all succeeded.
The run selected staging run `50927706825` attempt 1, artifact
`17491972822`, independently read back unexpired with the pinned raw
ZIP digest `e25eb6561022a34e07484edf54cfd660d9cf43e7fa8243a0e35d80c6d648e283`.

Stage and verify the approved exact artifact failed at
`docs/release/fdupdate/Stage-Release.ps1:216` with
`You do not have sufficient access rights to perform this operation or the item is hidden, system, or read only.`
The command removes the three verified temporary signature files and
their dot-prefixed `.signature-inputs` directory without `-Force`.
GitHub recorded the subsequent ZIP cleanup as successful and skipped
the publisher step, which is the only step that receives the FDUpdate
publishing secret. This run produced no upload, registration or receipt.

Unauthenticated local curl GETs over HTTPS without redirects returned
HTTP 404 for the latest manifest, the expected immutable manifest
`/manifests/fdemailclassifier/gh-50999294640`, and the approved
named artifact path. Latest manifest and named artifact gave the
same result before dispatch. Public readback agrees with the skipped
publisher. The SDK remains unissued.

Recovery is bounded to robust removal of the exact temporary signature
inputs after all existing verification succeeds, corresponding hosted
graph pin maintenance and focused local tests. Require independent
review of the exact corrected candidate, publish it through the
normal fast-forward path, rebind protected source approval to the
exact current main and verify all other approved pins. A new approved
dispatch can follow only after those checks through the coordinator.
The failed run remains preserved. CLI, server and any additional
applicable SDK or library packages still need artifact-specific authority.

- [Workflow run and jobs](https://github.com/fedrnv/FDEmailClassifier/actions/runs/50999294640)
- [Exact job](https://github.com/fedrnv/FDEmailClassifier/actions/runs/50999294640/job/157448252150)
- [Signed ZIP staging run](https://github.com/fedrnv/FDEmailClassifier/actions/runs/50927706825)

Policy SHA-256 `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`.
Repository rules SHA-256 `d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`.
