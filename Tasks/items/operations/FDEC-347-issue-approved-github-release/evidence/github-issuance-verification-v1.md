# FDEC-347 public GitHub Release receipt

**PASS ? AC-01 and AC-02.** [FDEmailClassifier SDK v0.1.0.0](https://github.com/fedrnv/FDEmailClassifier/releases/tag/v0.1.0.0)
is publicly accessible. GitHub release `493009367` was published at
`2026-12-22T14:47:47Z`. Tag `v0.1.0.0` resolves to producer
`93dbbe9d360fa11cb92713390ecc991c2fd5d85b` in both Git and the public API.
The exact production readiness commit is `b82f18796d5ab40dda6ac3181b05f81ff2813482`.
The binary SDK version is `0.1.0`, and the GitHub artifact manifest version
is `0.1.0+item.0`.

| Uploaded file | GitHub asset ID | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| `fdemailclassifier-sdk-0.1.0-linux-x86_64.tar.gz` | 922169796 | 14,755,930 | `bcdcd0430761132ce229bb0ce54bdcda1aa0c63f283e7310b68cc07bc0449311` |
| `SHA256SUMS` | 922170018 | 114 | `14463ff48cc9f21d36a5289ea420a1cd87460af4c0c0a020923e3965cad6d434` |
| `artifact-manifest.json` | 922170107 | 814 | `89cd86f24006ed790827ccb88c1dc897aa815682a20f6b5c595b7158bc554e42` |
| `artifact-manifest.sig` | 922170194 | 64 | `549b2af213ff54a24d4996a44519f2b8c1b8337d394edc727b9089dd0a0a7e18` |
| `public-key.bin` | 922170287 | 32 | `ce056e521afad01f209a7e60fadb891ee41182b3499bae57430449d304411c86` |

The [operator authority](github-issuance-authority-v1.json) applies to these
five exact files. The archive is the already verified Linux x86_64 binary SDK
with C ABI v1, C++17 headers and bundled notices. The other four files are
verification companions. The published notice states free distribution and
commercial use under applicable terms, with separately bundled third-party
terms. The uploaded SDK contains no model weights or datasets. GitHub
generates its ordinary links to the already-public tagged source tree.
The [local signed candidate verification](github-candidate-verification-v1.md)
records the exact license and provenance evidence, the SDK archive audit,
the changed-checksum and changed-signature rejections, and install/API checks
against the exact binary bytes.

## Approved manual issuance

Ran the [reviewed readiness](github-issuance-readiness-v1.json) via the
hash-bound local Python runbook and Git Credential Manager. GitHub REST API
version `2026-03-10`, Git normal no-force tag push, and the existing
noninteractive credential were used. This was the authorized manual
GitHub REST path. The earlier FDUpdate staging draft was preserved.
No hosted publication workflow was used.

- The exact lightweight tag push was verified with `git ls-remote --refs`
  and GitHub's exact Git ref endpoint.
- One fresh draft POST returned HTTP 201, request
  `C45E:87208:41AA49:6B8CF1:6B2A8D25`. A transient stale list gated
  uploads until a direct authenticated read and a refreshed listing proved
  the new draft, correct producer and exact empty inventory. Reconciliation
  request `CB1C:37B941:40B570:6A9B51:6B2A8D3A`. The draft POST was issued
  once.
- Each of the five upload responses was checked against the exact asset list
  with size and digest. All five authenticated draft downloads matched. The
  pinned Windows verifier and canonical signed dry run passed on those bytes.
- One draft promotion PATCH returned HTTP 200, request
  `FD80:3E5612:8DE5BE2:D62CC66:6B2A8D92`. The default paginated public
  list remained stale briefly. Direct anonymous release ID, tag release,
  latest release, alternate list and public release HTML confirmed publication.
  The promotion PATCH was issued once. Public exact-identity read request
  `F304:386823:5AE192:984DFB:6B2A8DD7`. Public HTML request
  `F308:DA243:305669:6E23BD:6B2A8DD8`.
- Downloaded each of the five named assets anonymously. Each length and
  SHA-256 matched the signed release inputs. Re-ran the canonical signed dry
  run on the downloaded files with the pinned verifier and approved public key.
  The [independent objective review](github-issuance-independent-review-v1.md)
  separately checked unauthenticated production readback.

Raw safe receipts remain in ignored
`local/evidence/FDEC-347/github-issuance-v1/`, SHA-256 below.

| Receipt | SHA-256 |
| --- | --- |
| `tag.jsonl` | `d1db4cd5f77ae453d2835df3873c6c5e7f62fcbb95cf1efa6e77f282986b78f7` |
| `draft-reconciliation.jsonl` | `2a6ab4d27666a2a195d9325ab82677f36570379585587692e15a041e828eff41` |
| `upload.jsonl` | `3f8d928a0845860376090a6aeaaa4e26e3bcb1b3ca313e20b45f2558218f98a4` |
| `verify-draft.jsonl` | `eeefa4e90c979c76e205dbd0c536c2e13e4609c21ba69682669affbf3c9646f3` |
| `public-reconciliation.jsonl` | `0c010b4ed2884af2d56e332cfcb4376701919a6a2ef9ec76f6ff3701bbf1b799` |

The disposable draft and public download directories were removed. The stable
signed candidate, reviewed runbook and readback receipts were preserved.

This task's first-closure request is `task_closed`. The accepted version
policy defines a distinct `release_published` transition after verified
publication. The current repository validator and allocator reject that
request type pending a dedicated verified publisher. The public release
was verified independently of that outstanding ledger integration, and this
closure supplies the exact operational receipt for a subsequent correction.
