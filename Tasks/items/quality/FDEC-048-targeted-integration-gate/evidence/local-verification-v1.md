# FDEC-048 targeted D007 integration gate

Candidate f8ee8a739a92bf586df0e9a973a545596e199ec0, tree
40b72c04d0fb3591911f60ff427cb0ac7495228f, and published claim
0086190d5227902152a1f7e0580e7031f6240b19. The
[gate procedure](../../../../../docs/verification/d007-security-privacy-gate.md)
identifies the scoped commands and fixtures. The result binds both the
owner-authorized FDTasks 5.13 policy and the native 5.6 identity required by
the existing downstream Epic validator.

## Fresh observations

| Stage | Exact run and outcome |
| --- | --- |
| Privacy and model protection | Windows Rust 1.98.0 locked/offline. `cargo test --locked --offline -p fdemailclassifier-core --test security` passed two privacy tests. `cargo test --locked --offline -p fdemailclassifier-core --lib prompt_matches_training_and_escapes_role_markers` and the same command with `rejected_activation_releases_candidate_without_changing_active_snapshot` passed one each. HTML extraction retained visible text and excluded inactive fragments and resource attributes, diagnostic errors excluded synthetic addresses, role markers stayed inside structured data, and the original model and its revision survived invalid activation. |
| Synthetic HTTP | `cargo test --locked --offline -p fdemailclassifier-server --lib validates_full_requests_and_recovers_with_the_real_synthetic_worker` passed one test. Invalid and incomplete requests were rejected, authority failure withheld batch results, and the next valid call recovered. |
| Language coverage | CPython 3.13.17, `python -B -m unittest discover -s training/eval/languages -v`, 5 tests in 135.698 s. All 119 buckets were present; the oracle never promoted unsupported buckets, and the pinned structural evaluator double stayed experimental. Missing, invalid and incompatible inputs were rejected, the original report was preserved byte-for-byte, and a rejected new destination remained absent. |
| Windows public contracts | `powershell -NoProfile -File tests/compatibility/verify-windows.ps1 -Scratch <owned-empty-directory> -ContractsOnly` passed. The committed ABI header, classification JSON Schema and OpenAPI matched the two independent historical baselines. All three synthetic incompatible copies failed the checks, original inputs were preserved and the accepted originals passed again. |
| Locked inventory | Ran `scripts/security/Export-CargoSbom.ps1 -OutputPath <scratch>` twice. Both outputs matched SHA-256 `92de708a9226fd2c31d49fa4861b196254c7a6747162ddcf775a1a998d2d41ab`, the exact FDEC-047 CycloneDX 1.6 schema-validated bytes (107, 89 and 106 graph components). Occupied output and missing parent failed. Existing output and three locks retained their hashes. |
| Linux SDK | On WSL2 Ubuntu 24.04.5 x86_64, Git 2.43.0 and GNU tar 1.35, ran `bash scripts/package/rust-sdk.sh "$candidate" "$output"` twice. Both archives matched SHA-256 `2e28035f8ab370a58d43623f0e1a514909a66b8030dc5f660fdbae57872a2fd9`. Extracted separately, ran `sha256sum --strict --quiet -c SHA256SUMS`, checked the candidate in BUILD-INPUTS.txt, and compared the two Windows notices against the exact Git blobs. Both notices appeared once in the member list and once with the matching hash in the manifest. Invalid revision produced no archive; occupied destination emitted the expected error and preserved the original bytes. After verifying 103 crate archives against the locked digests, `cargo build --locked --offline --target x86_64-unknown-linux-gnu -p fdemailclassifier-example` from the exact extraction passed in 1m 55s. Cargo emitted three existing dead-code warnings. |
| Advisory scanner | Ran `scripts/security/Invoke-CargoReview.ps1` with verified cargo-deny 0.22.3 SHA-256 `634edbb3b40146edad493c73167f40d39f83635488282b2ee16ce122119b2552` and a clean RustSec Windows worktree at the official snapshot `e38d1f9528843c0beafa140dfd9f646e74728dec`. All six locked default/all-features runs returned `advisories FAILED, bans ok, licenses ok, sources ok` and the wrapper returned a terminating block. Dalek appeared six times and each PyO3 finding twice. The output SHA-256 was `c0ebba13d5df7f42865f0b6c124f460488caeaeca6d31e561e54dda8591b5808`. Wrong tool SHA and wrong RustSec revision gave the expected explicit guards. The scanner checked each lockfile before and after each distribution's runs. |

Windows ran x64 MSVC with enabled administrator rights, Git 2.45.1.windows.1,
Windows PowerShell 5.1, Rust 1.98.0 and Cargo 1.98.0. Linux used the pinned
Rust/Cargo 1.98.0 executables. All checks used local technical fixtures
and cached locked inputs. The GitHub fetches retrieved Git source and
public RustSec metadata. The test workloads used no raw email, private data,
actual model weights, hosted acceptance tests or publication workflow.

## Accepted results reused

- **Native CPU.** The [FDEC-044 record](../../FDEC-044-performance-profile/evidence/local-verification-v1.md)
  captures actual release-mode Llama CPU execution with three process runs.
  The final run had five warmups, 50 measured advisory calls, one attempt,
  140.690993399 s end-to-end loop, 0.35538877643858746 requests/s,
  median 2685.240748 ms, p95 4383.491743 ms and 17,596 KiB peak RSS.
  The final executable and result were
  `7f9d24b8ffe4764189fc2dc1e7e8b143fa8f02b12f903bbb57ebeb99ac65ceea`
  and `22459fb0c1f635924e0a8bda5c230e6d3e33bcb1f535ffb299fae1df2f8c4c0d`.
  Its same-size invalid fixture was refused before model loading and
  the accepted result digest was unchanged. For exact-input reuse, compared
  the Git objects from `00db308d1bc624e64d634b9efc33d09ac0fa8eb4` for
  root Cargo manifests/lock/toolchain, crates/core, the training prompt
  and calibration boundary fixture. The only path difference was
  crates/core/tests/security/main.rs, outside the scoped Cargo --lib build.
  The published final harness, runner and documentation matched their
  FDEC-044 proof digests. Reconstructing the temporary include bytes directly
  from the frozen source matched `3cb12d4c28f69704e6e23799126fa7c7172ec52f56952bfe102bf2ede3aa99de`.
  Fresh Linux readback verified the 125,024-byte fixture SHA-256
  `88fe1b7d26a3938d624bcdc3ef652541b1559ce75741a64f53c24ea0a92ec604`,
  generator SHA-256
  `44d5f55f33d7a75241344458a83f5f63b1525be844e2df45ab662875e1b3981a`,
  clean llama.cpp revision `29b52d398b294509746ec0a3f28948a3107c0213`
  and backend license SHA-256
  `94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d`.
  The Rust/Cargo 1.98.0, GNU C++ 13.3.0, CMake 3.28.3 and WSL2 AMD EPYC-Milan
  4-core/8-thread topology and affinity 0-7 matched. The accepted
  performance run and its preservation negative were reused without
  rebuilding or retiming the executable.
- **Windows/Linux public runtime compatibility.** Compared FDEC-046 candidate
  `de0b3adc6f6d61b3a82859c30b377ec42b4d333d` to this candidate across
  root Cargo/toolchain inputs, crates, headers, bindings and their locks,
  examples and their locks, schemas, compatibility/conformance harnesses,
  prompt and calibration fixtures, and the D006 Windows gate. The path diff
  was empty. Verified the historical SDK and REST commits still resolved,
  and checked current Rust/Cargo 1.98.0, Windows Clang and clang-cl 21.1.6,
  llvm-readobj, Python 3.13.17 and Linux GNU 13.3.0 on the same hosts.
  The accepted [FDEC-046 records](../../FDEC-046-compatibility-regression-suite/evidence/local-verification-v1.md)
  bind the historical binaries, v1 checks, maturin 1.10.2 isolated wheel
  build and SDK/HTTP fixture execution. The fresh contract, HTTP and
  exact-package consumer tests exercise the direct changed-area bridge.
- **SBOM schema.** The reproduced SBOM digest equals the full bytes checked
  against the pinned CycloneDX schemas and graph consistency in
  [FDEC-047](../../FDEC-047-supply-chain-review/evidence/local-verification-v1.md).
  The locked graphs and exporter were compared against that run. Reused the
  accepted schema verdict for the identical bytes.

## Guard verdict and cleanup

AC-01 passes for D007 development integration. AC-02 passes for explicit
rejection and preservation across the checked boundaries. The technical CPU
run does not support accuracy, GPU or capacity claims. The language
coverage checks do not authorize any supported-language quality claim.
The compatibility evidence covers Windows and Linux x86_64 within its
published fixture matrix.

The advisory review remains blocked. Dalek 4.1.3 RUSTSEC-2026-0620 remains
in scope. The previous stable-build disposition covers only the reviewed
pinned configuration; any distribution needs its own build and flags
evidence. The PyO3 0.23.5 RUSTSEC-2025-0020 and RUSTSEC-2026-0177 paths
remain unresolved for Python release. This development gate does not grant
release clearance. Package checksum and notice acceptance establish
source-package integrity only. No package or model was distributed.

The first Linux candidate transfer stalled in the mounted-filesystem
checkout. The exact owned process was stopped, its private ext4 scratch
was removed and a direct exact-commit GitHub fetch succeeded. Two Linux
command-transport attempts failed before package assertions and were
corrected. The initial RustSec UNC checkout scan attempted all six
commands but did not establish the required verdicts. It was discarded
and the same pinned revision was checked out as a native Windows worktree
for the verified scanner output. The Windows build target was cleaned
with Cargo (2,308 files, 927.1 MiB) and the Linux consumer target was
cleaned with Cargo (1,071 files, 518.2 MiB). The owned Windows scratch and
Linux ext4 fixtures were verified removed. The shared caches, reusable
technical CPU inputs, owner checkout and prior task paths were preserved.
The clean task worktree is eligible for ordinary Git removal after
published closure readback.

Independent review of the exact gate candidate is FDEC-049.
