# FDEC-333 retained Inbox host compatibility

This read-only checkpoint reconciles FDEmailClassifier main
`daba2aa96e9ad738de5dd72bc2c5d9ff4b922148` (tree
`26cdfc00bf918dfb4881617364a35454308d946a`) and FDFiles main
`a1bb3b5a2a75b530bb0346e1022d1be445450b48`. FDTasks 5.13 policy SHA-256 is
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a` and
FDEmailClassifier repository rules SHA-256 is
`d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`.

## Verified host route

FDS-2253 satisfies the host-route prerequisite recorded in the
[retained gate preflight](retained-gate-preflight-v1.md) and
[host handoff](retained-host-handoff-v1.md). FDFiles now has an explicit
`reduced_topics` managed Inbox profile. Its adapter calls the installed SDK's
`prepare_topics_candidate`, binds the candidate and original request to the
host's current authority, and uses the managed Inbox discovery, dispatch,
publication and category read path. FDFiles main at readback is eight commits
ahead of the closure. The intervening changes are confined to security audit
and erasure paths. [Reviewed reduced route](https://github.com/fedrnv/FDFiles/blob/2acee6c46d54726615f26a51a6e5c2e00d181066/src/fdfiles/fdec_reduced_topics.py), [FDFiles comparison](https://github.com/fedrnv/FDFiles/compare/b9f7a2c7f76441ed4f65d00044849f4bf4cf3d46...a1bb3b5a2a75b530bb0346e1022d1be445450b48)

The [FDS-2253 Done event](https://github.com/fedrnv/FDFiles/blob/b9f7a2c7f76441ed4f65d00044849f4bf4cf3d46/Tasks/items/email/fds-2253-fdec-reduced-topics-host/events/20261222T145354Z-08-status_changed.json)
`EVT-38b7a46e-09fd-45a6-8879-10939c59ca7e` binds closure SHA-256
`6fda4509b5a4dbee041a246b0e3a42486cd03e0a023d429773258b04c788d9a9`.
The reviewed host source was `2acee6c46d54726615f26a51a6e5c2e00d181066`
(tree `cd396b8564ec6729012a5ee15cef5c9bd8a7ccf3`). It used SDK source
`2b0cbe09a5bfd60e9f46987457139a37fc155476` and an installed Windows x64 CPython
3.13 native CPU wheel. The [wheel provenance correction](https://github.com/fedrnv/FDFiles/blob/40cdea8cfeda9d97a65d1b7fcc4761dfe40c742d/Tasks/items/email/fds-2253-fdec-reduced-topics-host/evidence/20261222T144631Z-sdk-wheel-identity-correction.json)
records raw wheel SHA-256
`600d1adc43b6148ed6dfa5e91c465f8e76491c87f55f36b514b5967ab6ca2f44`.

Independent review `FDS-2253-R001` accepted the local synthetic scope. The native
Inbox tests used signed synthetic packages and invented mail. They verified
classification and abstention, request and revision binding, authority changes
and revocation, and ordinary Inbox access without a classifier result when
admission failed. The review retained one reproducible baseline owner-erasure
failure outside this compatibility scope. [Independent review](https://github.com/fedrnv/FDFiles/blob/b9f7a2c7f76441ed4f65d00044849f4bf4cf3d46/Tasks/items/email/fds-2253-fdec-reduced-topics-host/evidence/20261222T145354Z-independent-objective-review.json)

## Retained gate restart conditions

FDEC-331 and FDEC-332 are Done. FDEC-EPIC-D014 remains parked in Planned under
the [owner priority event](../../../../epics/FDEC-EPIC-D014/events/20261220T065950Z-owner-priority.md).
FDEC-333 is Planned with AC-01 and AC-02 pending. FDEC-334 depends on the
passing retained gate.

The [retained inventory declarations](retained-gate-preflight-v1.md) cover
private preparation. FDS-2006 revoked its one-shot full-package diagnostic
grant. FDS-2124's full-package scope covers its target installation at
`files.fedrv.de`. The available records contain no current rights decision or
installation authority for this exact local reduced package. [FDS-2006 local qualification](https://github.com/fedrnv/FDFiles/blob/b9f7a2c7f76441ed4f65d00044849f4bf4cf3d46/Tasks/items/email/fds-2006-fdemailclassifier-mail-integration/evidence/20261218T085723Z-trained-topic-inbox-qualification.md), [FDS-2124 source scope](https://github.com/fedrnv/FDFiles/blob/b9f7a2c7f76441ed4f65d00044849f4bf4cf3d46/Tasks/items/operations/fds-2124-activate-topical-inbox/evidence/20261218T110023Z-production-source-scope.json)

Resume after D014 is scheduled and the operator provides exact provenance and
current private-use rights for the retained 833 model and evaluated prompt,
an independently trusted issuer key and local installation identity, current
authenticated signed status and an independently maintained revision floor,
and an installation-bound v2 grant with purpose
`fdfiles-private-topic-classification/v1`. The grant must authenticate the exact
`fdec-topics-only-package/v1` manifest bytes and bind the canonical evaluated
prompt digest and language. Freeze the compatible published host and SDK in
the protected local cache and staging environment. Run the positive and
negative Inbox scenarios with the exact retained candidate and invented mail,
including the publication fence and safe unclassified fallback.
