# FDEC-315 aggregate review and preceding synthetic checks

A separate read-only reviewer independently recounted all seven retained
24-input cases, their comparisons, resource figures and successful systemd
terminal states. The observed unit timestamps establish sequential execution
in the order 7, 1, 2, 3, 4, 5, 6. The reviewer confirmed the public aggregate
and found no further task acceptance blocker within the stated diagnostic
scope. The reviewer shares the workspace, did not repeat inference, and does
not provide legal or production approval.

Before selected full-profile inference, the original bootstrap's synthetic
`fdec315-case-selftest-v1` completed at 11:04:50 UTC, with invocation
`6862c46deb0f4ea9ad9e1d8b9802b707`, systemd success, exit status zero and an
absent or empty cgroup. The full selected profile started at 11:29:38 UTC.
The random-model preflight and its stale-observation failure and recovery are
documented in `technical-preflight-v1.md`.

The retained local session log also records, before that selected start, eight
successful synthetic trace tests at 10:49:38 UTC, including incomplete tails,
fallbacks and out-of-order events (tool call
`call_91328a329f0e414aab337d06cd9c43cb`), and three successful synthetic
recount tests at 11:13:51 UTC, including incomplete, failure and OOM inputs
(`call_c0b1d597ce4746c295a69201d7e3c278`). Their commands used Python unittest
discovery for `test_trace_accounting.py` and `test_case_recount.py` under this
task's scripts. The separate reviewer considered this recovered record but did
not independently inspect the local session log. The subsequent cross-platform
rerun is recorded in `aggregate-local-checks-v1.md`.

These are component-level synthetic checks, not a demonstrated end-to-end
recovery of every possible failed systemd case. The gated supervisor preserves
the active marker on unsuccessful or uncertain completion; full automated
failure reconciliation is not established. The earlier full-profile case and
the three guard controls lack nonce-bound process receipts. Their association
with saved files relies on trusted root-host observations, not independent
process attestation. Six subsequent partial cases have nonce-bound receipts.

Correction to the rounded cgroup range in `profile-summary-v1.md`: the observed
range is approximately **2.625–2.755 GiB**. These measurements include
verification and filesystem cache. All security quality, real-mail use,
distribution, deployment and release limitations in the individual results
remain open.
