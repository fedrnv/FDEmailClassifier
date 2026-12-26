---
schema: fdec-independent-review-result/v1
review_id: R001
review_task_id: FDEC-334
epic_id: FDEC-EPIC-D014
candidate_sha: fa81c2878c73a996c99632e722eadf9867fb3156
candidate_tree: 8b78a9b548ec5eae21f4b8f3cf2d4dfd17fc6aaa
policy_sha256: ddb4f644496956b9fd2ba45752a62e3fd6800412ef477aeb882f4214c46a8403
gate_result_sha256: 316a3f9236d95417909f4754d682a83a96ebf971de4bd9707f379646456bbe38
gate_closure_proof_sha256: 6726299dc54aaa018d4a1ba0c3efb09ba1f12a767e828017dd61f15f8ff0c4d7
developer_policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
repository_rules_sha256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
ledger_sha: b1c0f30854faeead47588361a7de4c1c4bf82390
created_at: 2026-12-26T23:22:26Z
request_sha256: 4eed0c8efc25554c5b8938da0a5eaf4177983a1c87a6a5d01f5c4ccb5ac71368
reviewer: codex-fdec334-r001-independent
result: Accepted
---

# D014 independent Level-0 review R001

**Accepted.** This round covers the exact FDEC-333 Windows CPU gate, its managed
FDFiles subscriber and the native Python SDK. A fresh owner-authorized Codex
task context using `gpt-6.2-sol` performed this review independently of
FDEC-331, FDEC-332, FDEC-333 and FDS-2361. It used the same administrative
development host and consumed the original protected run as hash-bound
evidence. The independent replay used published Git objects, frozen export
bytes, the installed SDK and invented fixtures.

## AC-01 Exact technical candidate and outcome

I verified the latest FDEC-333 Done proof and original detailed PASS receipt,
their topic gate source and tree, exact policy and repository rules, the
two prerequisite revisions and the canonical PASS link. The prior Done
publication at `f01d5d7bf9be57a85f50b0aabdf975e5385946d9`
binds the unchanged detailed receipt. The later canonical record identifies
the same execution candidate and evidence.

The FDFiles execution revision `e3dc63fa495a77fc7591276f6754f520b81d126d`,
independently accepted FDS-2361 source
`43a1bb9a7a19e999419af75f98e243a3e576a5f1`, and verified Done publication
`6f87c7fc420603195279e87c3ce9b88f7444b997` share the same production
`src` tree `3bd8a34b061897ab5502ff5c89a0fa381870f3ed`.
I matched every actual export file to its exact committed blob, 1,849 files
including all 923 production source files and all 912 test files. The single
scoped difference between the tested and accepted producer revision is the
synthetic observer in `tests/test_fdec_reduced_topics_integration.py`.
The actual retained driver imports the unchanged `test_fdec_mail_results.py`
fixture helper. I verified the FDS-2361 Done event
`EVT-ecb97baf-7208-4088-ab33-6891a0cb812b`, closure evidence, PASS receipt
and separate independent Accepted verdict with zero blocking findings.

The frozen FDFiles v1 classification schema matched SHA-256
`049add9a257a8fc5f9da370c3d61108434354c294205f025f4e06aab9577cf46`.
The actual retained CPython 3.13.17 extension matched SHA-256
`c5832f62b88e428462bdd00384cfe19114eec19159a3262f4ade5b548f4d0f62`.
The SDK build revision has the same Cargo locks, crates and Python SDK
bindings as the exact gate source. The hash-bound driver forwards the original
managed startup to the native SDK and observes four threads. Both captured
driver reports matched the detailed receipt exactly. The managed log has
six passing scenario markers and four native receipts within the 300-second
request deadline. The classified invented mail yielded topics work and
finance, unknown priority and security, and a review suggestion. Paired
provenance matched the installed candidate and current scoped grant, the
category read included the result, and ordinary Inbox retained the messages.
The observed topics and elapsed time describe those invented examples.

## AC-02 Admission, request binding, and compatibility

The closed retained manifest accepts exactly the 833 model and its evaluated
prompt. A fixed schema and provider, manifest and canonical prompt hashes,
fixed logical roles, per-payload size and digest checks, and bounded cache
snapshots establish the two-payload identity. The CPU profile opens provider
833 only. It needs no second provider, base encoder, spam or phishing head
or calibration. The existing full selected package and host configuration
have separate paths. FDEC-331 and FDEC-332 record focused full-selected,
Python and C ABI checks. FDS-2361 independently verified that the explicit
thread ceiling applies only to the reduced managed profile and that
omission preserves the SDK default.

The SDK verifies the topic-specific grant purpose, installation, exact
manifest, canonical prompt, language and trusted status. The host reloads
current authority and checks its journal, time and lease inside the final
publication transaction. The native session checks authority at startup,
submit, bind and serialization. A changed status pointer invalidates the
session. The result requires the opaque receipt, original exact subject,
body and HTML mode, and the same candidate instance. Cancellation and
closure fence usability. FDFiles additionally requires the original message
and processing revisions and uses one handoff per lease. A negative
outcome leaves ordinary Inbox available.

The retained driver changed the prepared subject after the real receipt
and observed rejection by the original SDK bind. It observed a stale result
following a message update and a consumed result on repeated completion.
It advanced only the isolated clock into expiry just before the original
final check and observed failed publication and unavailable prior categories.
Expired startup denied use. A separate fresh process with current authority
and the prompt but no model reached original SDK preparation, failed
closed, left ordinary Inbox accessible and saved no paired classification.
I consumed the separate FDEC-332 and FDS-2361 synthetic records for
wrong-purpose, revoked/replaced authority and cancellation, including
cancellation after wait or bind and the host's transactional publication
fence. The original managed retained gate did not reproduce those additional
synthetic cases.

Independent supplemental checks invoked `python -B -m unittest -v` against
the frozen FDFiles export and retained production SDK with these methods:

- `tests.test_fdec_mail_results.FdecMailResultsTests.test_content_change_and_revert_invalidates_even_with_same_provider_revision_and_clock`
- `tests.test_fdec_mail_results.FdecMailResultsTests.test_workspace_revocation_and_legacy_results_fail_closed`
- `tests.test_fdec_host_authority.HostAuthorityWebTests.test_absent_and_invalid_config_leave_mail_and_status_unchanged`
- `tests.test_fdec_host_runtime.HostRuntimeSyntheticTests.test_threads_reject_unsupported_values_and_non_reduced_profiles_before_preparation`

The first attempt on the system interpreter failed to import its
`cryptography` dependency. The existing FDFiles verification interpreter
with `cryptography` 50.0.2 passed the first three cases and explicitly
skipped the synthetic-feature-only fourth case with the production SDK.
The verified FDS-2361 native receipt and independent producer review cover
the thread validation. No product code changed during this review.

The independent context used no protected weights, active grant, private
trust material, live mail, deployment or hosted acceptance. The original
gate recorded removal of the temporary mail data, duplicated staged input
and protected staging files. Independent test fixtures were temporary.
The retained SDK, export and bounded gate evidence remain available.
The clean owned detached checkout is eligible for removal after verified
publication.
