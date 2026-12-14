---
schema: fdec-independent-review-result/v1
review_id: R001
review_task_id: FDEC-035
epic_id: FDEC-EPIC-D005
candidate_sha: d11304da0463c5e800c472a43421b863a2757cf2
candidate_tree: b7771b15bbccb0aecd306a50696a05f6ad182e40
ledger_sha: 137c6ccf4fde6cb9cdf951c2b1e787f06564424f
policy_sha256: ddb4f644496956b9fd2ba45752a62e3fd6800412ef477aeb882f4214c46a8403
gate_result_sha256: 9e49a5cb7d04c05894ac9aaa2399c13e248b0571d3529e1e08a7b8c523757f21
gate_closure_proof_sha256: 43aa2fd9ee320f4be4742f8e7972df4e227ae29d96e54e72f8abe2b75a0c641a
developer_policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
reviewer: codex-fdec035-r001-independent
result: Accepted
---

# D005 independent acceptance review R001

**Accepted** for the frozen SDK software, stable ABI v1, and local artifact scope.
A fresh owner-authorized Codex context (gpt-6.2-sol), independent of Epic
implementation and FDEC-034 execution, used the same administrative
development host and only published source and evidence plus the exact retained
local test artifacts.

## AC-01

Replayed the D005 Epic specification and six Epic events from Git. The original
membership FDEC-029 through FDEC-035 has one append-only addition, FDEC-323.
The six implementation members FDEC-029, FDEC-030, FDEC-031, FDEC-032, FDEC-033
and FDEC-323 were Done, with unique canonical first-closure requests. FDEC-323
depends on FDEC-029, and its explicit addition to FDEC-034 completes the gate's
dependency set. FDEC-034 is Done and is the sole prerequisite of this review.
D005 was Active and its D004 prerequisite was Done. The candidate-to-request
diff contains only twelve Tasks additions in the matching gate/review events,
evidence, request and first gate version request. `git diff --check` passed.
The Git identities and governing rule bytes matched the published bindings.

Rehashed 433 binding occurrences across 140 canonical paths in FDEC-034's two
readiness records, gate result and closure proof, and FDEC-035 claim readiness.
Each was read as an exact Git blob at request commit
5e880754782bf60945561d7b1eb2bf5966d59bdd. Inspected the six implementation
verification records and their relevant source. Rust's versioned public SDK
requires a typed host-owned runtime; its owned request supports synchronous
and asynchronous consumption and cancellation. The generated C ABI uses fixed
types, static error text, typed opaque handle lookup, one-shot wait, result
quota reservation and bounded caller buffers. Its fallible ABI calls contain
Rust unwinding. The C++ wrapper uses move-only RAII and translates statuses on
the C++ side after the ABI call returns. Python uses typed bindings and a native
one-shot request, with test factories gated separately from the ordinary wheel.
The conformance probes exercise the full v1 classification, including all
three nested security fields and recovery after typed errors.

Independently ran the existing scoped runner at the exact detached candidate
with Windows x64 CPython 3.13.17, Rust/Cargo 1.98.0, clang/clang-cl 21.1.6 for MSVC,
offline Cargo and local Ubuntu 24.04 WSL. Exit 0, four real SDKs, six installed
wheel checks, four linked C11 and four linked C++17 cases, zero skips.
The frozen Linux C++17 example and contract also compiled with warnings as
errors using `wsl.exe -d Ubuntu-24.04 --exec sh examples/cpp/verify-linux.sh --compile-only`.

```powershell
$wheelRoot = 'C:/GitHub/fdec032-wheel-verification-20261214'
$wheelName = 'fdemailclassifier-0.0.0-cp313-cp313-win_amd64.whl'
$env:CARGO_NET_OFFLINE = 'true'
py -3.13 -I -B tests/conformance/d005_gate.py --candidate d11304da0463c5e800c472a43421b863a2757cf2 `
    --ordinary-wheel "$wheelRoot/ordinary/wheels/$wheelName" `
    --synthetic-wheel "$wheelRoot/synthetic/wheels/$wheelName" `
    --wsl-rust-archive '/root/.fdec323-owned.PnhlLog6/published/fdemailclassifier-rust-sdk-linux-x86_64-source.tar.gz'
```

The retained FDEC-032 wheel digests matched, ordinary
`2a3f971e838c5ed538d47590eb595704ce71449fde73a5d10f98fff92f88a7ec`
and synthetic `d6a87380477a5bd751072bf38a837e91f973650e29e9dc64cb2f8377e3c7e84d`.
The Git diff for binding, crates and locked root inputs since wheel source
`549533121ce1b26cb6494c1a7ec8240f4090c47d` was empty. Read-only ZIP integrity and
metadata checks found the development identity, Apache-2.0 metadata, typing
files and one extension in each wheel. No license payload files or weights
appeared in either wheel. These are local development artifacts; external
distribution requires separate actual-artifact license and notices review.
The source archive SHA-256 `5c4a8f2145d94d7719f01988514fc337931a3b3e09de8b6ee5cfde24a741cba3`
matched FDEC-323. The 154-entry manifest and 152 Git payloads matched bytes,
including Apache-2.0 LICENSE, NOTICE and pinned third-party notice inventory.
The archive assembly script is identical at its published source
`9cda156b0b03e0c9aacdd8a89c76a0088dcc6a08` and the candidate. The existing
FDEC-323 Linux native CPU check remains evidence for its exact synthetic
technical fixture. No license or rights decision was promoted to external
distribution approval.

## AC-02

All four installed or linked SDKs returned the expected native invalid-attempt,
missing-body and cancellation errors. The C checks verified output preservation,
result copy sizing, handle lifetime, quota recovery and exclusion of fixture
exports from the ordinary DLL. C++ exercised move-only ownership, cancellation,
and cleanup during unwinding. Both Python wheels rejected unadmitted models;
the synthetic wheel also passed one-shot completion, active cross-thread
cancellation and fixed-input rejection. A mutated in-memory copy of archive
NOTICE failed its manifest hash while the retained archive stayed untouched.
Independently invoked the frozen conformance comparator with `py -3.13 -I -B -`
and `runpy.run_path("tests/conformance/run.py")`. It rejected a changed nested
security field, a duplicate nested member and a substituted cancellation code,
then accepted the original complete transcript.

## Scope and cleanup

The candidate checkout stayed clean and the runner cleaned its own temporary
builds and environments. The prior FDEC-032 and D011 deletion denials remain
recorded in their closure evidence. Their targets, retained wheels and Rust
archive, and the original workspace were preserved. The review used invented
fixture mail and local artifacts. Its acceptance covers the SDK software and
local identity, ownership and compatibility evidence. Real mail, accuracy,
production inference or model admission, release and redistribution were
outside this review.
