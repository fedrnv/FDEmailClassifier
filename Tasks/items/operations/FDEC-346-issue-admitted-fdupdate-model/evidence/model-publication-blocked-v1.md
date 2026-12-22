# FDEC-346 FDUpdate publication checkpoint

FDUpdate model `0.1.0` is blocked after two HTTP 503 responses from the same authorized GitHub manual publication run. The model archive, local verification and GitHub staging are complete. No public model receipt was observed. AC-01 remains incomplete.

| Identity | Exact observed value |
| --- | --- |
| Authorized installed source and tree | `fef72e6d900ee66de25f9b8c06784dee7b899b56`, `8186687d9e5295d8cb01b2074393226f10311535` |
| Activation readiness SHA-256 | `f05d89eb12133ccc5089f052225f8c6786ee988d34a656688dd58231d291eb9f` |
| Exact model target and version | `fdemailclassifier/model/linux/x86_64`, `0.1.0` |
| Admitted and cleared model archive | `fdemailclassifier-model-linux-x86_64.tar.xz`, 473,668,104 bytes, SHA-256 `190ec259de8258b7b0a5e67bca217ba40675ae0e2e48a31a7f0cbe8600ef89df` |
| Draft and Actions ingress | Draft GitHub release `493069238`, asset `922358490`. Successful staging run `51097500260`, attempt `1`, job `157783482543`, Actions artifact `17563313231`. Exact ZIP 474,520,315 bytes SHA-256 `aeea6ee6297f4cf364d2c90a51c3caaea6a77862981058b9458a2fbdffbae0d2`. |
| Publication run | `51097882528` on the exact authorized main checkout. |
| Attempt 1 | Job `157784824918`. Publisher step began `2026-12-22T15:37:28.4185107Z`. `2026-12-22T15:38:00.1844065Z Publication rejected with HTTP 503`. Exit 1. |
| Attempt 2 | Same-run failed-job rerun under coordinator authority, job `157788689393`. Publisher step began `2026-12-22T15:42:06.7448723Z`. `2026-12-22T15:42:41.0660115Z Publication rejected with HTTP 503`. Exit 1. |
| Deterministic exact request and release IDs | `github-51097882528-203c2d057bfe861169bd594856f04372`, `gh-51097882528-203c2d057bfe861169bd594856f04372` |

Both jobs succeeded through checkout approval, exact selected model stage identity, ZIP download, canonical detached signature and artifact verification, and downloaded ZIP cleanup. Both failed in the publisher API step. The pinned helper reports this exact diagnostic after receiving a non-2xx response from its FDUpdate upload connection. The GitHub Actions job logs contained no accepted receipt. Attempt 2 retained the original run ID, source, creation time, published manifest, staging artifact and protected input digests. The coordinator performed no third attempt and dispatched no new run.

After both attempts, anonymous HTTPS readback of the exact prospective model manifest and the exact named model digest URL returned 404. The project-wide latest endpoint returned 200 and retained SDK `0.1.0` with SHA-256 `bcdcd0430761132ce229bb0ce54bdcda1aa0c63f283e7310b68cc07bc0449311`. The coordinator independently streamed the prior SDK named archive again after attempt 2. It returned HTTP 200, exactly 14,755,930 bytes and the same SHA-256. The prior immutable manifest returned HTTP 200, 1,213 bytes and SHA-256 `d16e34c5d45b57f12d832f491479641ffe9c35cce7570425186c9f9241c32aa5`. After the newer model stage was created, authenticated default SDK staging selection still returned SDK run `50927706825`, artifact `17491972822`. Only the six approved model-specific environment pins were created. Existing SDK and shared approvals were verified unchanged during setup.

## Server-side reconciliation

The authoritative FDUpdate source on GitHub main was `f6d51260106efe0c813aaef431a0f42d8e507393`. Its publisher maps OIDC JWKS transport or parse, current registry and runtime state availability, staging I/O or finalization, provenance policy availability, storage placement, backend scope setup and retention catalog errors to 503. The edge can also rate limit. The current observable response does not distinguish these classes. Storage placement, when configured, requires the selected member to accept 473,668,104 bytes under its per-artifact ceiling and remaining capacity and to have a valid reachable root and state journal.

The publisher can durably journal an artifact and its receipt before retention refresh or insertion returns 503. FDUpdate delivery fails closed without an available catalog entry. A matching request replay can return the original durable receipt before this retention insertion path runs. Public 404 therefore leaves the exact server effect unresolved.

Resume only after the authorized FDUpdate operator correlates the exact request and release IDs in publisher audit and receipt state, immutable artifact store, storage placement and available retention catalog. If the exact receipt or object is already durable, recover its authorized public catalog state and verify its original receipt and exact bytes. If the operator proves that no durable commit occurred, resolve the evidenced server condition through the existing FDUpdate authority and revalidate the exact release input, authority, original plan time and current stage artifact before coordinating any further effect. Preserve the signed bytes, original request identity and approved route. Complete AC-01 with exact public receipt, version and tuple, downloaded bytes and bundled notices, followed by immutable SDK readback.

The exact model manifest, signature and approved ZIP remain in ignored task-owned storage. The existing original retained stock archive, staging draft, Actions artifact and published readiness are preserved. The closed draft remains unpublished and the reserved draft Git tag was absent at verified ingress readback. The model-specific protected values remain pinned to the original installed checkout for reconciliation. No version request is associated with this blocked checkpoint.

- [GitHub staging run](https://github.com/fedrnv/FDEmailClassifier/actions/runs/51097500260)
- [Publication attempt 1 job](https://github.com/fedrnv/FDEmailClassifier/actions/runs/51097882528/job/157784824918)
- [Publication attempt 2 job](https://github.com/fedrnv/FDEmailClassifier/actions/runs/51097882528/job/157788689393)
- [Exact prospective FDUpdate manifest](https://update.fedrv.de/manifests/fdemailclassifier/gh-51097882528-203c2d057bfe861169bd594856f04372)
- [Prior immutable SDK manifest](https://update.fedrv.de/manifests/fdemailclassifier/gh-51000229497-f5c964b6ef94cedce77f8c275b564e54)
