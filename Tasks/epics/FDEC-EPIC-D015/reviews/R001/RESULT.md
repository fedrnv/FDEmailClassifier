---
schema: fdec-independent-review-result/v1
review_id: R001
review_task_id: FDEC-338
epic_id: FDEC-EPIC-D015
candidate_sha: 6f5c6f388099bb0dd1fa871e8303841d41355058
candidate_tree: 5449e407d8d3cd7997d0c9d063291aaf8302b472
ledger_sha: 93e99d10883546788db416f1a980f36648877f54
policy_sha256: ddb4f644496956b9fd2ba45752a62e3fd6800412ef477aeb882f4214c46a8403
gate_result_sha256: 831a4dd911c6c5741c416390b98367bdc6bdd9f363e2ee5bac932719fa9fef99
gate_closure_proof_sha256: e1a0c356fc730c7a2895710cff7c78f9bbad0d7a167f9a95bc8fff5f5c1361e7
developer_policy_sha256: 195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a
repository_rules_sha256: d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8
created_at: 2026-12-20T07:59:22Z
request_sha256: 29b3fb86ac72eb67ef5569310904a2ae658b5587f46ff134d9eb6678c2683333
reviewer: codex-fdec338-r001-independent
result: Accepted
---

# D015 independent Level-0 review R001

**Accepted.** This round covers the exact FDEC-337 candidate and its
FDEC-336 implementation, which differ only by append-only lifecycle
records. A fresh owner-authorized Codex context using `gpt-6.2-sol`
performed the review independently of FDEC-336 and FDEC-337. The reviewer
used the same administrative development host and independently replayed
the published Git, wheel, model and sample records. The gate's VPS and
FDFiles tests are consumed as bound evidence.

## AC-01 Exact candidate and measured workload

The exact candidate is `6f5c6f388099bb0dd1fa871e8303841d41355058`,
tree `5449e407d8d3cd7997d0c9d063291aaf8302b472`. The implementation is
`713d0b82925dd45c8cda2a1e37925cfbd6838c08`, tree
`19b30efe78c59c3ddf5516ba289e89a6a339906a`. Lexical Git diffs through
the immutable request/claim contain only task, gate, version-request and
review additions. Git blob replay checked the bound implementation and
gate closure records and the gate-result payloads.

The exact benchmark archive matched the published digest with the original
Windows archive setting. An explicit LF-only archive changed the tar digest.
All five members matched Git after CRLF-to-LF normalization, with newline
conversion limited to the three Python sources.

I regenerated the model in memory from the exact published fitter and
re-encoded the frozen corpus. The 21,208-byte artifact and the corpus
matched both recorded runs. The fitter derives bounded positive
log-likelihood weights from 120 distinct authored synthetic English
and Russian examples across 12 labels. The benchmark corpus is separate
and shares no complete training string as a subject or body. The frozen
Rust path consumes those weights as binary word features, doubles the
subject contribution and applies score and separation thresholds before
returning one topic or abstaining. The installed Python wrapper and its
native extension digest match the retained wheel and the bound report.
These are scenario results for authored inputs, with no measured real-mail
accuracy, coverage across languages, or calibrated confidence.

For each run I checked the exact frozen sequence of all 52 unique IDs,
the expected label and the actual status and topics. Each had 48 matching
topic outcomes, four for each label, and four expected abstentions.
Every sample had a positive integer nanosecond duration, with no errors,
timeouts, missing entries, or exclusions. The gate mean was 0.587815 ms
and the maximum was 1.097287 ms, within the respective 60 ms and 150 ms
limits. The independent replays of the FDEC-336 accepted run yielded
0.612428 ms mean and 1.196875 ms maximum. The gate recorded preparation
and start separately at 0.654185 ms and three disjoint warmups of
0.477315 ms, 0.483166 ms, and 0.432530 ms.

The gate measured one in-flight request at a time through the installed
SDK, one CPU-affined worker and a queue capacity of one on the isolated
VPS. The monotonic timer includes input normalization, inference, wait,
binding, serialization, decode and validation. The 52-case workload
includes 24 HTML entries and combined input lengths of 40 to 15,537 UTF-8
bytes. The standalone FDEC-336 16 KiB smoke and the initial run whose
control harness failed remain separately identified in immutable evidence.
The reported means and maxima cover the accepted warm sequential
workloads. Service transport, concurrency, system load and deployment
performance are outside the measured boundary.

The Rust and Python path ties a pending result to an opaque receipt,
exact input and body mode, candidate instance, and live session. It checks
authority before queueing, binding, and serialization and checks cancellation
and session closure before returning usable output. The signed status pointer
change invalidates the session. The trusted host supplies the authority and
owns final atomic publication. The gate reports passing wrong-artifact,
wrong-purpose, malformed signed model, candidate capacity, HTML mode,
request identity, cancellation and revocation controls.

I also re-archived the committed FDFiles source at
`3bf7c117f5814585e883a77ad8b6d57fa7218c89` and matched the gate input
digest. The exact two committed FDFiles tests cover ordinary authenticated
Inbox while category unavailable and rejection of stale publication after
message, processing authority and model changes. The separate populated
fixture explicitly calls the SDK and the actual FDFiles queue and WSGI
boundaries. It reports categories unavailable and ordinary Inbox HTTP 200
after bad artifact admission and again after revocation, with the stale
lease rejected and zero classification rows. The compact model was
exercised through the SDK. Live FDFiles service activation of that model,
current FDFiles tip, live mail, production credentials, and release are
outside the reviewed acceptance.

## AC-02 Review identity and cleanup

This verdict binds the exact published R001 request, gate result and gate
closure proof. Review replay used only synthetic and committed materials
and the existing retained wheel. It created no VPS stage, signer, deployment
or external hosted run. The gate's evidence records readback of its removed
owned stage and ephemeral signer. The review used an owned disposable
detached LF checkout, eligible for ordinary Git removal after publication
readback. The pre-existing exact wheel remains available.
