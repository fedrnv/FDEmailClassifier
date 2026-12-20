# FDEC-056 D008 local integration gate

**PASS for AC-01 and AC-02.** The exact published candidate was
03fac957e18c6a25af4d00f636ba68a5eb676939 with tree 869600595b17f79d538ffad0bfa4893f19ab8dbd.
The owner claim was published at 8951cd83eecbcf298e9ab3f3a9c0be2aac1f5023. Manual FDTasks 5.13 policy
195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a and repository rules
d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8 governed the work. The
historical FDTasks 5.6 gate schema pin is ddb4f644496956b9fd2ba45752a62e3fd6800412ef477aeb882f4214c46a8403. FDEC-342
limits acceptance to the local distribution candidate.

The reproducible invocation is recorded in
[D008 local integration gate](../../../../../docs/verification/d008-distribution-gate.md).
The final run used an elevated Windows x64 Server 2025 session,
PowerShell 5.1.26100.33648, git version 2.45.1.windows.1, CPython 3.13.17, Node 24.22.1
and Rust/Cargo 1.98.0. The installed Python executable was selected explicitly
because the host also had a WindowsApps alias. The managed runner seeded an
offline project-local Cargo home with checksummed crates from an existing
read-only local cache. The winning console log SHA-256 is 01ddffe995098679181613178b33707ee596b8a00761bdb19020d338703283fd.

| Criterion | Focused command or scenario | Outcome |
| --- | --- | --- |
| AC-01, AC-02 | Assert-HostedBuildGraph on the actual candidate and PowerShell docs/release/rollback/test-workflow-policy.ps1 | PASS. Exact manual build/packaging, cleanup and dormant FDUpdate recipe graphs. The fixture rejected unreviewed triggers, indexed or working input changes and unexpected workflow placements. |
| AC-01 | scripts/verification/d008.py archive and input checks | PASS. Verified the 330,489-byte SDK and its outer receipt, 212 inner checksums, and 210 tracked payloads directly against the producer at 93dbbe9d360fa11cb92713390ecc991c2fd5d85b. Current tracked SDK payload and recipe agree with that producer. Exact Windows package, Linux native payload and rollback input comparisons passed against the accepted predecessor commits. |
| AC-01, AC-02 | cargo +1.98.0 test and build --manifest-path scripts/release/Cargo.toml --locked --offline | PASS. All five contract tests passed, including trusted key and signature changes, unsafe assets and incompatible platform, ABI and model format. The same locally built verifier served both SDK consumers. |
| AC-01, AC-02 | Shared SDK scenario in scripts/verification/d008.py | PASS. One signed archive and signature passed the production stager and the archive-only GitHub unsigned and signed preflight. The socket-blocked FDUpdate peer validated the emitted multipart plan and asset digest, lost-response idempotent retry, conflicting request and bad receipt. The stager rejected a same-length byte change before handoff and removed the partial stage. The signed preflight rejected the same tampering even with an updated unsigned receipt and emitted no partial report. Original archive, outer receipt and inbox bytes retained their identities. Both GitHub modes reported issuance disabled. |
| AC-01, AC-02 | docs/release/fdupdate/Test-StageRelease.ps1 and node --test scripts/publish/test-dry-run.cjs with the built verifier | PASS. SDK, CLI, server and separately admitted synthetic model scenarios all passed their mock transport checks. Missing model rights, admission and protected model digest failed closed. All 37 local GitHub and registry preflight tests passed, including signed inventory, compatibility, approval and integrity failures. |
| AC-01, AC-02 | node --test docs/release/rollback/cleanup.test.cjs and unchanged FDEC-054 rollback proof | PASS. All seven cleanup tests passed including pagination, terminal errors, 404 handling and retention at the strict ten-day cutoff. Rollback approval and host recovery remain covered by the same runbook and pinned proof. |
| AC-01, AC-02 | scripts/version/Test-VersionPublication.ps1 | PASS. Local bare-origin fixture allocated items and one Epic, resolved the competing side-parent merge, and checked exact Git identities, idempotent replay/reclosure and rejection without moving authoritative fixture state. |

The SDK SHA-256 is 97eb4179a928e429728079a9c4cf840391c86e8ef2716eb3a64acd8ae3cec26f.
Its receipt SHA-256 is d731c2cdb2360aba14e178c890b02f851af53a49f0c23d46976167ed55a4bbae.
Native Windows and Ubuntu builds, the deterministic Ubuntu archive production
and the FDUpdate registry/gateway fixture were reused against exact accepted
inputs. The frozen FDUpdate job input comes from
08eb43300c7052902f57b722586ba7e564009e9f, tree
ce9e6ee044ead628c6e44c6f2beba8b4a5a36fc8.
The final gate rechecked its publisher, original Cargo lock and configuration,
and three exact fixture digests. The upstream backend previously exercised
separate synthetic assets in-process. The exact SDK went through the mock
wire peer in this gate. License evidence and model decisions were synthetic.
The predecessor artifacts and main ledger were preserved.

Managed temporary directories for the verifier, graph, stager, Node suites and
local version fixtures were absent after successful exit; the exact candidate
was clean. The raw local log is retained by digest for review. The only task
publication after the frozen candidate is the append-only completion evidence
and first request. The main ledger remains 0.0.9.10, sequence 182 pending D008
review and Epic closure. No hosted dispatch, production credential, model
access, external update, tag or release occurred. FDEC-057 provides independent
review of this passing candidate.
