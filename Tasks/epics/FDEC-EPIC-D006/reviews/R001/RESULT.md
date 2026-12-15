---
schema: fdec-independent-review-result/v1
review_id: R001
review_task_id: FDEC-042
epic_id: FDEC-EPIC-D006
candidate_sha: 4dee04f7b21a8b66e21568268ff47684a38c9160
candidate_tree: a9cace39c07ab94bd03523540d438498c6af754f
ledger_sha: 42ee62d103f49acfb2152b5bf8d9ef550f7bac9f
policy_sha256: ddb4f644496956b9fd2ba45752a62e3fd6800412ef477aeb882f4214c46a8403
gate_result_sha256: f14a0b4a48c9737d07403ce9d3e0f5d2e8f20b3beb0778e9fdc3913c83f5520c
gate_closure_proof_sha256: 231f003acadf65fe36d16b82c8e6bb2d8f020159aeff4847cb508dcdcd258e84
developer_policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
reviewer: codex-fdec042-r001-independent
created_at: 2026-12-15T09:38:11Z
result: Accepted
---

# D006 independent acceptance review R001

**Accepted** for the frozen optional REST v1 service, advisory client and
local deployment scope. A fresh owner-authorized Codex context using
gpt-6.2-sol reviewed the exact published inputs. The reviewer was independent
of the D006 implementation and the FDEC-041 gate run. The review used the
same administrative development host and synthetic loopback fixtures.

## AC-01

Replayed the D006 membership and status stream. D005 is Done and D006 is
Active. The five functional members FDEC-036 through FDEC-040 and their
targeted gate FDEC-041 are Done. Verified the six canonical first-closure
requests and every verification payload bound by their first-closure
proofs. FDEC-042 depends on FDEC-041. Git confirmed the passing candidate
commit and tree, an empty candidate-to-review-claim diff outside Tasks,
and a clean diff check. Rehashed 212 binding occurrences from exact Git
blobs across FDEC-041 readiness (95), gate result (17), closure proof (65)
and FDEC-042 readiness (35) using their published acquisition bases.
The review claim and request were published at c225d1002f6f33609c51c2b130a6dacca425164f.

- **FDEC-036 and FDEC-038.** The server requires numeric loopback binding,
  origin-form requests and numeric loopback Host values, denies browser
  Origin/preflight and requires bounded bearer syntax before body extraction.
  The shared limiter applies to both configured classification routes and
  compares configured and supplied SHA-256 digests in constant time. The
  embedding Rust SDK host owns model admission, per-input authority and the
  pre-publication recheck. The metadata-only binary returns 503 for
  classification. V1 schema/media boundaries and strict object input validation
  agree with the exercised routes. The documented trust model assumes a
  trusted host, loopback plaintext and an aggregate authenticated limiter.
- **FDEC-037.** Both routes share two active and four waiting job slots.
  Permits and aggregate observations track the handler lifetime. Batch
  preparation precedes submission, results keep input order and grant checks
  precede response publication. Diagnostics use fixed error codes and metrics
  carry counts and durations. The service and CLI source maintain the
  raw-mail and credential logging boundary.
- **FDEC-039.** The build archives tracked paths and uses digest-pinned
  Linux/amd64 build and runtime images, locked dependencies and a non-root
  runtime. Compose uses a preloaded image, numeric loopback, a read-only
  root and an external read-only model volume. Reviewed FDEC-041's exact
  candidate identity, image ID, archive hash and commands for CPU build,
  save/remove/reload, network-disabled notice verification and actual
  Compose. The published smoke result records missing-volume and invalid-port
  refusal, the preserved synthetic marker and service teardown. The archive
  and private engine were disposed of by FDEC-041. This review used their
  published evidence. GPU coverage is opt-in configuration rendering.
- **FDEC-040.** The independent Rust example uses a fixed loopback endpoint,
  bounded reads, curl configuration on stdin and validated advisory output.
  It avoids proxy and curl startup configuration and does not follow a
  redirect. The guide defines the REST v1 integration boundary. The release
  dependency path and tests work without an FDFiles runtime.

The project LICENSE, NOTICE and package metadata declare Apache-2.0 for
project code and preserve third-party terms. The root lock, pinned
toolchain, license policy, project notices, tracked dependency notices
and audited server/core source match the FDEC-038 license-check source
3189ccea42d6f92e931170ff3c4759dd03ff1774 for the checked paths.
The Windows gate verified all 103 example registry dependency tuples
against the root lock. FDEC-041 verified 115 packaged project and
dependency notice files byte for byte in the Linux image. The locked
curve25519-dalek 4.1.3 advisory remains recorded. The upstream affected
AVX-512 backend for this version requires nightly, and the reviewed
Windows and Linux builds use Rust stable 1.98.0. This supports acceptance
within the pinned technical scope and leaves actual-asset redistribution
and release security qualification to their respective authorized work.
[RustSec advisory](https://rustsec.org/advisories/RUSTSEC-2026-0620.html)

## AC-02

Independently ran the frozen command below on Windows x86-64 with Rust/Cargo
1.98.0 and curl 8.21.0.

```powershell
powershell -NoProfile -File scripts/d006-service-gate.ps1 -Candidate 4dee04f7b21a8b66e21568268ff47684a38c9160 -Scratch C:/GitHub/fdec042-test-scratch
```

Exit 0. Five real server loopback tests and one actual client executable
test passed with zero failures and zero skips. The script also verified
public links, REST v1 request/response references and the 103 lock tuples.
The trusted negative cases exercised invalid/missing or oversized payloads,
invalid bearer and origin, throttling, queue overload, disconnect
cancellation and timeout. Rejected bodies and credentials produced static
errors and did not submit jobs. Canceled and timed-out work produced no
partial response, and subsequent valid work succeeded. The executable
test verified invalid local fixture and bearer inputs caused zero HTTP
calls. It also checked that the synthetic 401/307 responses, invalid
JSON/media, oversized response and actual standalone 503 emitted only
redacted diagnostics and no decision on stdout.

## Cleanup and scope

The frozen checkout stayed clean. The example's loopback port 18740 was
free after the replay. Cargo clean removed the owned build directory and
the reviewer removed the now-empty C:/GitHub/fdec042-test-scratch.
The checkout was restored to the published claim for append-only closure.
Independent review found no blocking issue within the accepted local
technical scope. Real mail, real model admission, inference quality or
phishing reliability, hardware GPU execution, distribution and hosted
deployment remain outside this acceptance.