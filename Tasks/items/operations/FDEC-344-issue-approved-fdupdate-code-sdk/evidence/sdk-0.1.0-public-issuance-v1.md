# SDK 0.1.0 public issuance

FDUpdate registered the first binary Linux x86_64 SDK for the public
`fdemailclassifier` repository on `https://update.fedrv.de`.
The coordinator verified protected approvals for authoritative main
`19da8ad5fa6180290ce3686fb2322f6a21eaf2ca`, approved manifest SHA-256
`311ff57876a3f2b8939f151bc8a736fff3b4d8cf46e8d020bcfef10912ba5712`,
and unchanged exact signing, staging and destination pins. Installed
workflow `463529246` SHA-256
`2f772a12f0f48b240076ab76d611dc53dad025d7f75c090c7bbb03f18f99d7d9`
ran on GitHub-hosted Ubuntu from `main`.

Corrected run `51000229497` attempt 1, job `157451317019`, completed
successfully. GitHub step readback confirmed exact source approval,
staging artifact resolution, ZIP download, detached signature and staged
artifact verification, ZIP cleanup and FDUpdate publication.
The staged release used original run `50927706825` attempt 1, artifact
`17491972822`, raw ZIP SHA-256
`e25eb6561022a34e07484edf54cfd660d9cf43e7fa8243a0e35d80c6d648e283`.
The pinned publisher checked the response release ID, sequence, artifact
digest and payload digest format. Its receipt stdout at
`2026-12-22T07:27:44.9197174Z` confirmed
`FDUpdate publication accepted; release gh-51000229497-f5c964b6ef94cedce77f8c275b564e54`.

| Independent local readback | Result |
| --- | --- |
| Unauthenticated HTTPS GET of exact immutable and latest public manifests, with no redirects | Both HTTP 200 and byte-identical. Signed envelope SHA-256 `d16e34c5d45b57f12d832f491479641ffe9c35cce7570425186c9f9241c32aa5`. |
| Parse the FDUpdate envelope and compare the payload to the approved release and receipt identity | Signed envelope key ID `validation-release-key`. Payload SHA-256 `977c906d34f862f538493c2b742076a4f53365c3362589354d178462dda8bf43`. Active sequence `51000229497`, exactly one artifact at the expected immutable release-bound download URL. Exact tuple `fdemailclassifier/sdk/linux/x86_64`, version `0.1.0`, byte count and hash matched. |
| Unauthenticated HTTPS GET of exact approved named archive, with no redirects | HTTP 200, `application/octet-stream` attachment `fdemailclassifier-sdk-0.1.0-linux-x86_64.tar.gz`. Streamed exactly 14,755,930 bytes. SHA-256 `bcdcd0430761132ce229bb0ce54bdcda1aa0c63f283e7310b68cc07bc0449311`. |
| Read approved license entries directly from the downloaded archive without extracting it | All five regular entries matched the FDEC-343 license evidence. `LICENSE`, `NOTICE`, `licenses/llama.cpp-MIT.txt`, `licenses/rust-std-1.98.0/COPYRIGHT`, and `licenses/compiled-components.json`. |
| `powershell -NoProfile -File scripts/validate_tasks/repository.ps1` on corrected source | PASS: 233 records, immutable history, graph, requests and hosted publication boundary. |

The local readback used curl with HTTPS, TLS 1.2 minimum, bounded size/time
and zero redirects, and Python's standard JSON, SHA-256 and tar readers.
The protected hosted job verified the detached FDEC-051 signature. Local
FDUpdate envelope work checked signed metadata and exact bytes. Client
signature trust and install/update/rollback acceptance remain part of the
downstream FDEC-349 gate. The temporary downloaded files were removed.
Preserve the staging artifact and hosted evidence.

AC-01 is verified for this SDK only. The authorized publication comment was
“Free of charge. Commercial use allowed under applicable license terms.
Linux x86_64 SDK.” AC-02 is covered for the SDK route by the reviewed local
negative cases and the first attempt's recorded fail-closed staging error,
skipped publisher and public 404 readback. The corrected run used a new
source-bound dispatch after reconciliation and independent review.

Required CLI, server and any additional applicable SDK or library packages
remain open. Resume only once each exact artifact and target has separate
license, signature, destination and operator authority and current
readiness. FDEC-344 is not closed. No task or release version request is
associated with this partial issuance.

- [Corrected workflow run](https://github.com/fedrnv/FDEmailClassifier/actions/runs/51000229497)
- [Exact GitHub job](https://github.com/fedrnv/FDEmailClassifier/actions/runs/51000229497/job/157451317019)
- [Exact immutable FDUpdate manifest](https://update.fedrv.de/manifests/fdemailclassifier/gh-51000229497-f5c964b6ef94cedce77f8c275b564e54)
- [Exact public SDK archive](https://update.fedrv.de/downloads/fdemailclassifier/by-sha256/bcdcd0430761132ce229bb0ce54bdcda1aa0c63f283e7310b68cc07bc0449311/fdemailclassifier-sdk-0.1.0-linux-x86_64.tar.gz)

Policy SHA-256 `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`.
Repository rules SHA-256 `d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`.
