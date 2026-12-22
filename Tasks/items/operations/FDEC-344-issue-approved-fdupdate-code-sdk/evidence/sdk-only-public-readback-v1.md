---
schema: fdec-sdk-public-readback/v1
task_id: FDEC-344
created_at: 2026-12-22T21:32:35Z
source_sha: 9bbfaf79f6ab25865b744837ac604a49d1cf29a6
source_tree: 255588a324d9bd944b764e490552ebdc6520b5ad
---

# FDEC-344 Linux x86_64 SDK 0.1.0 verification

The FDEC-344 owner scope amendment and exact acceptance matrix cover one
already issued FDUpdate binary SDK. FDEC-343 records the accepted operating
path, signed staging inputs and license audit. GitHub-hosted run
`51000229497` attempt 1 (job `157451317019`) ran the corrected workflow on
`19da8ad5fa6180290ce3686fb2322f6a21eaf2ca`. The stage verified the approved
artifact and the detached FDEC-051 signature. The publisher accepted
`gh-51000229497-f5c964b6ef94cedce77f8c275b564e54`. See the
[published issuance record](sdk-0.1.0-public-issuance-v1.md) for staging,
source and separate exact production authority.

## AC-01

Two fresh anonymous HTTPS GETs on local Windows returned HTTP 200 without
following redirects. The manifest response was `application/json` and
the SDK response was `application/octet-stream` with attachment filename
`fdemailclassifier-sdk-0.1.0-linux-x86_64.tar.gz`.

| Exact public response | Bytes | SHA-256 |
| --- | ---: | --- |
| [Immutable FDUpdate manifest](https://update.fedrv.de/manifests/fdemailclassifier/gh-51000229497-f5c964b6ef94cedce77f8c275b564e54) | 1,213 | `d16e34c5d45b57f12d832f491479641ffe9c35cce7570425186c9f9241c32aa5` |
| [Named SDK download](https://update.fedrv.de/downloads/fdemailclassifier/by-sha256/bcdcd0430761132ce229bb0ce54bdcda1aa0c63f283e7310b68cc07bc0449311/fdemailclassifier-sdk-0.1.0-linux-x86_64.tar.gz) | 14,755,930 | `bcdcd0430761132ce229bb0ce54bdcda1aa0c63f283e7310b68cc07bc0449311` |

For each row, use the URL above and the listed byte count for `$limit`.

```powershell
curl.exe -q --fail --silent --show-error --proto '=https' --tlsv1.2 --max-redirs 0 --connect-timeout 10 --max-time 100 --max-filesize $limit --dump-header "$path.headers" --output $path --write-out '%{http_code}' $url
(Get-Item -LiteralPath $path).Length
(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash
```

With Python's standard `json` and `hashlib`, parse the signed envelope
and SHA-256 the UTF-8 bytes of its `payload` string. The fresh payload
SHA-256 was
`977c906d34f862f538493c2b742076a4f53365c3362589354d178462dda8bf43`.
Its signed envelope and artifact metadata name `validation-release-key`.
Its release sequence is `51000229497`. The one artifact has the exact
immutable release-bound URL and the tuple
`fdemailclassifier/sdk/linux/x86_64`, version `0.1.0`, 14,755,930 bytes
and the archive digest above. The published staging record establishes
signature verification. Client trust and install/update/rollback behavior
belong to FDEC-349.

With Python `tarfile.open(archive, "r:gz")`, enumerate and inspect
regular members without extracting files to disk. The 245 unique regular
members contain the C and C++ headers, static and shared SDK libraries,
checksum file and licenses. No weights or datasets are present. Read the
following five members with `TarFile.extractfile` and SHA-256 their full
bytes. All matched the published FDEC-343 license audit.

| Member below the SDK archive root | Verified SHA-256 |
| --- | --- |
| `LICENSE` | `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` |
| `NOTICE` | `f252cfc36865886b4a700cfc08077351c283dce890a735fee68ecdc58630245c` |
| `licenses/llama.cpp-MIT.txt` | `94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d` |
| `licenses/rust-std-1.98.0/COPYRIGHT` | `172020dbfd5b53a226dfde77616190a48dcff519b0bc0e6deb91a8450782c4af` |
| `licenses/compiled-components.json` | `4487fa4daedd6efc44d3a3259266e1b0baa8207687b1eb6f1c0719813c4e7ad9` |

The exact approved distribution comment was “Free of charge. Commercial
use allowed under applicable license terms. Linux x86_64 SDK.”

## AC-02

The [failed attempt record](sdk-0.1.0-dispatch-50999294640-attempt-1.md)
and [reviewed recovery readiness](sdk-0.1.0-staging-cleanup-fix-v1.json)
prove that run `50999294640` attempt 1 failed in stage cleanup, skipped
the only publisher step and left the expected immutable manifest and named
archive at HTTP 404. The recorded local negative checks covered exact
authority and input pins, stage signature and metadata requirements, and
scoped publication. The separately approved corrected run used the same
artifact, signed ZIP and destination. The current task verified the receipt
via public GETs with zero deployment, upload or registration actions.

FDEC-346 owns the separately admitted model and remains blocked pending
FDU-295. Current-release CLI and server exclusion comes from the owner's
scope amendment. Any later CLI or server release requires separate
acceptance, packaging and production authority.

Canonical record verification uses `powershell -NoProfile -File
scripts/validate_tasks/repository.ps1`, the shared `Assert-AcceptanceMatrix`
check and `git diff --cached --check`. The worktree uses LF. Temporary
readback includes only the downloaded archive, manifest and their HTTP
headers. Preserve the prior signed stage and published artifacts.
