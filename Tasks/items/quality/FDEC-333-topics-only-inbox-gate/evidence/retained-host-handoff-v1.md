# FDEC-333 retained topic Inbox host handoff

This read-only preflight pins FDEmailClassifier
`2b0cbe09a5bfd60e9f46987457139a37fc155476` (tree
`8bb95507f2e65e5bcc04448a95b6528b7238f0e1`) and FDFiles
`0b8a7b08bad4736defabdfdadf829ab2ac1fcd0a` (tree
`c8328a57c28c314bf7aaba0aa697e292e3346594`). FDTasks 5.13 policy SHA-256 is
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a` and
repository rules SHA-256 is
`d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`.
FDEC-331 and FDEC-332 are Done. D014 is Planned under the December 20 owner
priority event. FDEC-333 is Planned and FDEC-334 depends on its passing gate.

## Published host compatibility

The FDFiles update from `fe190db6f` changed task records only. The current
source has no caller of `prepare_topics_candidate`. Its legacy `topic_only`
configuration passes `model_roles=('provider_833',)` to the full-package
`prepare_candidate`, then calls `PreliminaryCandidate.prepare_native` and
requires `NativeClassifier` in `src/fdfiles/fdec_host_runtime.py:202-220`.
`src/fdfiles/fdec_authority_issuer.py:24,206,280` enforces and emits the full
purpose `fdfiles-private-classification/v1`. The retained package requires
`fdec-topics-only-package/v1` and an installation-bound v2 grant with purpose
`fdfiles-private-topic-classification/v1`.

The FDFiles Inbox/classifier maintainer is the receiving implementation owner.
FDS-2122 is the prior host binding work, FDS-2006 is the prior exact-model
Inbox integration, and FDS-2008 is the category reader. Their published closure
actor was `codex-fdfiles`. All three and their parent FDS-EPIC-D084 are Done.
The reduced-package host change needs a separately accepted FDFiles item.
FDS-2124 is closed production activation under separate scope.

## Required host contract

- Add an explicit operator-controlled route for the retained reduced package.
  The current SDK's `PreliminaryTopicsCandidate` starts a `TopicsSession`
  directly with host-controlled signed inputs, deadlines and staging. Its
  submit call takes current signed inputs and returns `TopicsBoundRequest`.
  Wait for `TopicsPendingBoundResult` and bind the original subject, body and
  HTML mode with the exact request and candidate. Read the bound result with
  current signed inputs. Preserve bounded cancellation, one-time consumption
  and startup status binding. A changed authority status requires a fresh session.
- Supply a typed, authenticated candidate use check for the reduced route.
  `HostAuthority.bind`, `InboxDiscovery`, `BoundCoordinator` and
  `PreliminaryReadFence` currently require exact full-package types.
  `_check` and `candidate_identity` in `src/fdfiles/fdec_preliminary_fence.py`
  require the full-package `observe_use` and `PreliminaryUseObservation`.
  The public topic candidate exposes no equivalent observation. Agree on a
  typed SDK observation or an equivalent verified host binding that checks
  the reduced candidate's manifest, canonical prompt and language, grant,
  issuer, installation, status digest and revision, and check time. Carry that
  identity across discovery, dispatch, persisted provenance and category reads.
  Keep the legacy full/profile identities and the separate compact artifact
  contract compatible. Keep their grants, receipts and epochs distinct from
  the retained route.
- Preserve the host writer transaction for final publication. Keep the
  before/after authority checks, captured message and tenant/account revisions,
  opt-in, generation, lease and cancellation fence, paired result and authority
  rows, and current category read fence. Keep waits outside the writer. Record
  independently authenticated revocations even when the candidate cannot load.
  Retain ordinary Inbox access and the unclassified fallback on failed admission,
  missing model or loss of authority.

## Local input and acceptance handoff

The retained inventory SHA-256 remains
`1d7ff2d9d67e41f77f88b9ded367efea25c33a02c9b581b9dc692fe58eabc983`.
It declares private candidate preparation only. Filesystem lengths matched the
declared model and prompt lengths. No model or prompt payload was opened. The
inventory supplies no signed reduced manifest or current installation authority.
The previous FDS-2006 owner scope and revoked diagnostic grant bound the full
package manifest and descriptor. FDS-2124 scoped its use of those same
full-package identities to its target installation. The reduced local route
requires its own applicable provenance
and rights, independently trusted issuer key and current authenticated status,
rollback revision floor, and a matching purpose-specific installation grant.

For host verification, use a locally generated, signed synthetic two-payload package,
invented mail and the real SDK types. Demonstrate valid v1 classification and
abstention through the queue and category read, rejection of a substituted
request or candidate, and cancellation or a content, opt-in, lease or
authority change before final publication. Verify missing model and denied
admission leave Inbox usable and unclassified, and the full/profile routes
still pass their direct compatibility checks. For FDEC-333 AC-01 and AC-02,
repeat the relevant positive and negative scenarios with one frozen published
host, SDK and exact authorized retained two-payload candidate on local CPU.
The source inspection and previous synthetic runs leave both criteria pending.
