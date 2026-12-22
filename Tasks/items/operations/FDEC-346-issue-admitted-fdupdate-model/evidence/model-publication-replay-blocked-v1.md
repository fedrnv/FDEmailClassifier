# FDEC-346 exact model publication replay blocked

The single FDU-294 recovery replay finished without a public receipt. GitHub run `51097882528`, attempt `3`, job `157846966770`, completed with failure at `2026-12-22T16:55:04Z`. All approved source, stage/artifact download, detached signature and artifact verification, and downloaded ZIP cleanup steps passed. The protected FDUpdate publication step returned HTTP 409 at `2026-12-22T16:55:02.2357876Z` and exited 1 at `2026-12-22T16:55:02.2454606Z`. The allowlisted job readback showed no accepted receipt.

The original manual run retained checkout `fef72e6d900ee66de25f9b8c06784dee7b899b56` and creation time `2026-12-22T15:36:31Z`. The selected model ZIP is `474520315` bytes with SHA-256 `aeea6ee6297f4cf364d2c90a51c3caaea6a77862981058b9458a2fbdffbae0d2`, stage run `51097500260`, attempt `1`, artifact `17563313231`, expiring `2027-01-02T15:35:21Z`. The canonical original plan SHA-256 is `52ebc54f3f7c5d48263f5b42f1f95760c8630b741cd92a9f916534ddb4e2ef6c`, expiring `2026-12-29T15:36:31Z`. The exact plan identities remain `github-51097882528-203c2d057bfe861169bd594856f04372` and `gh-51097882528-203c2d057bfe861169bd594856f04372`. The requested model is `fdemailclassifier/model/linux/x86_64` `0.1.0`, `473668104` bytes, SHA-256 `190ec259de8258b7b0a5e67bca217ba40675ae0e2e48a31a7f0cbe8600ef89df`.

| Anonymous readback after attempt 3 | Result |
| --- | --- |
| Exact immutable model manifest | HTTP 404 |
| Release-bound model archive and exact named digest archive | Both HTTP 404 |
| Prior SDK immutable manifest and project latest | Both HTTP 200, 1,213 bytes, SHA-256 `d16e34c5d45b57f12d832f491479641ffe9c35cce7570425186c9f9241c32aa5` |
| Prior named SDK archive | HTTP 200, full 14,755,930 bytes, SHA-256 `bcdcd0430761132ce229bb0ce54bdcda1aa0c63f283e7310b68cc07bc0449311` |

FDUpdate main `bf0ab288b395fe1ab89c18cd524261575387150b` mapped several post-staging conditions to 409, including authority guard, request or provenance replay/reconciliation, policy revision change and repository gateway finalization. The reservation can precede gateway finalization. The HTTP response and public 404s cannot establish whether the attempt created a reservation, receipt, object or other durable state. FDU-294 proved absence for attempts 1 and 2 and qualified the live staging fix before this attempt. That determination does not settle attempt 3.

AC-01 remains incomplete. AC-02 stopped the operation at the failed receipt and preserves the exact identities for reconciliation. The FDU-294 single replay is exhausted. An authorized FDUpdate operator must correlate the exact request/release, time and artifact with the audit and current authority/provenance, gateway journal and backend, placement and retention state. Continue only from the published exact reconciliation and corresponding owner-authorized recovery path. Preserve the signed inputs, unpublished draft and hosted staging artifact. The hosted job cleaned its downloaded ZIP, and both SDK checks streamed without retained downloads. No closure request is created.

- [GitHub attempt 3](https://github.com/fedrnv/FDEmailClassifier/actions/runs/51097882528/attempts/3)
- [Exact GitHub job](https://github.com/fedrnv/FDEmailClassifier/actions/runs/51097882528/job/157846966770)
- [Exact expected FDUpdate model manifest](https://update.fedrv.de/manifests/fdemailclassifier/gh-51097882528-203c2d057bfe861169bd594856f04372)
- [Prior SDK immutable manifest](https://update.fedrv.de/manifests/fdemailclassifier/gh-51000229497-f5c964b6ef94cedce77f8c275b564e54)
- [FDU-294 live repair and original retry handoff](https://github.com/fedrnv/FDUpdate/blob/bf0ab288b395fe1ab89c18cd524261575387150b/Tasks/items/maintenance/FDU-294-public-artifact-publication-http-503/evidence/HANDOFF.md)
