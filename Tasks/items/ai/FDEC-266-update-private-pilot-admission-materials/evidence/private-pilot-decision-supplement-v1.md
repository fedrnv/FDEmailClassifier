# Selected FDEmailClassifier: private FDFiles pilot decision supplement

**Prepared:** 2026-12-05, against classifier claim `0d040d1` and FDFiles
`2d8fcc61`. This supplements the accepted FDEC-260 decision package; it does
not replace it. The owner has requested the integration and authorized the
private diagnostic. This document prepares the remaining decision using the
evidence already available; it creates no signature, current model grant,
mailbox consent, deployment or release.

## Decision proposed for the accountable operator

Continue preparing a private, local, opt-in FDFiles trial with the exact
candidate below. Initially expose topic labels as advisory virtual Inbox and
All Inboxes groups, preserve the provider folders and let people inspect results
and provide feedback. A per-message correction interface is not established by
the cited integration tasks and would need its own implementation. Do not
execute suggested actions or claim spam, phishing or
malware protection from the current evaluation. This is a staged test of the
owner's requested automatic sorting, not completion of that outcome. Continue
implementation and synthetic checks while resolving the conditions below.

**Present decision state: preparation is supported; live processing is not yet
qualified.** The evidence supports the bounded synthetic diagnostic already
performed. It does not establish that the exact complete model, intended
hosted access, current issuer and specific mailboxes have all passed the
project's real-use conditions. In particular, determine the material
calibration-source and applicable license questions below. `DEVELOPMENT.md`
requires fail-closed handling of uncertain licensing. A missing source record
is not, by itself, a finding of withdrawal, infringement or prohibition.

The operator can use the completed facts and checklist here to make a scoped
decision; neither the owner request nor this document is a substitute for an
actual decision record. No new archive, external specialist or repeat of the
owner's request is assumed necessary. If a material fact remains unresolvable
from existing records and source terms, record the precise missing fact and
decision boundary before identifying an appropriate way to resolve it.

## Candidate, provenance and current evidence

| Component or question | Evidence and assessment for this exact pilot |
| --- | --- |
| Package identity | Evaluated manifest SHA-256 `c5c9711c7c0e2fb8155ca8337cccf50c16de0e2300179540e1af407c8f024689`; selected classifier description SHA-256 `5406ce2eac1606d55371e0429e8fc820062c2887deb7c0456d7c1de5448c1249`. Prior authenticated inventory covers 39 payloads. Both selected FDEC-215 and FDEC-223 handoff receipt HMACs were subsequently verified. These checks bind bytes and keys; they do not prove reviewer identity, present consent or a use grant. |
| Base encoder and general providers | The pinned Qwen3-0.6B [license at revision `c1899de`](https://huggingface.co/Qwen/Qwen3-0.6B/blob/c1899de289a04d12100db370d81485cdf75e47ca/LICENSE), checked 2026-12-05, is Apache-2.0. That is evidence for the base component, not clearance for every adapted weight or input. Historical assignments bind the 833 and 1,234 respective provider training rows to the pinned Kamisori/Gemma-generated source, the 330 validation rows to triage, and the same 150 test rows to Sinabis. Historical source-purpose grants and the 2026-12-01 source-only recheck are narrower than current end-to-end admission. |
| Security heads | Exact selected weight hashes match historical FDEC-161/181 heads. Linked reports and code support a bounded inference that their training texts came from the same Gemma-source selection; the underlying rows were not independently replayed in that check. Model-assisted review and later calibrations must be assessed separately. |
| Calibration | Exact phishing calibration SHA-256 `0abde56d2b09dde97a95724817e0afbdbba84e6851e990c14399f4194764113f`; spam calibration SHA-256 `f128dfde32c3ae62e720bd08927d2db2cf28b6ebdf672cf6990b2a9072cc46b3`. Both are bound to the selected description. |

The calibration hashes authenticate bytes, not the licenses of the underlying rows.
The exact descriptions point to FDEC-231/232 reports and their Git object IDs;
the reports themselves were not found in the bounded available stores and
archives. The selected isolation report links aggregate role counts, while the
identity and rights of every later validation addition remain unestablished.
Neither scalar calibration values nor aggregate counts prove a source license.

The selected fits' 150 historical test identities are one shared set, absent
from supplied current revision 10; this does not establish withdrawal. The
supplied current review anchors differ from the selected fits' historical
anchors. Receipt authentication supersedes the older statement that the two
handoff keys were unverified, but does not repair that anchor mismatch.
Reviews recorded in the existing evidence expire at `2026-12-05T20:44:07Z`;
even before expiry they must match their intended snapshots. Recheck currency
at actual use time, never extend a signature by changing its file. The
accepted FDEC-087 historical return remains a separate exact-input replay.

## License and access assessment to complete

The Kamisori source card's Apache-2.0 declaration and Gemma-generation
description are relevant but do not by themselves establish all source,
review or derived-model rights. The historical FDEC-104 assessment considered
the distinction between email classification and generative imitation as a
limited basis for further checks; it did not itself approve subsequent training,
evaluation or distribution. The [current Gemma Terms of Use](https://gemma.ai/resources/terms/),
last modified 2026-04-01 and checked 2026-12-05, distinguish generated
outputs from defined model derivatives. Their definition of a derivative
includes certain transfers of model patterns or outputs intended to make
another model behave similarly. Decide applicability against the actual
generator, fit and review method; do not infer either applicability or its
absence merely from a dataset label or from this classifier having a different
purpose. If applicable, evaluate use restrictions and any required notices and
recipient terms. These terms are not automatically a prohibition.

Separate the two pilot scenarios:

1. **Owner-only local testing:** identify the actual controller, purpose and
   installed model, then assess use rights and the missing calibration source
   evidence for that specific private inference scenario.
2. **Access by other people or customers:** document who receives the
   classifier's functionality and how. If Gemma derivative terms apply, their
   distribution definition includes certain hosted API or web access; keeping
   weights private alone does not answer that question. Assess any applicable
   Section 3 conditions and downstream terms for the actual arrangement.

For both, read the existing historical source audit, fit/review method and
calibration evidence first. Document whether the intended trained model or
aggregate thresholds are affected by each relevant source condition, giving
the reason and remaining uncertainty rather than assuming license inheritance
or no obligation. Use the existing exact report and commit hashes to identify
any specifically necessary evidence. Public distribution of model weights is
a different decision with its own artifact-specific audit; hosted functional
access can nevertheless raise a distribution question before public downloads.

## Technical and quality evidence

FDEC-265 executed the exact selected full classifier through the ordinary
bound Python CPU interface on a private VPS and one invented input. Both
general providers, the base encoder, two heads and both calibrations were
exercised. It returned a schema-valid `classified` envelope with one topic.
The available aggregate does not establish whether provider fallback occurred
or disclose the specialist decisions. The issuer, signatures and clock were
test fixtures. This is not a real mailbox, FDFiles end-to-end or accuracy test.

The run used 300-second startup and request limits and a 12 GiB cgroup memory
limit; peak cgroup memory was 9,036,894,208 bytes, with no recorded OOM.
Total elapsed time was 329.91 seconds including authentication, preparation,
loading and request processing; it is not the duration of a single request.
FDS-2041 added protected v2 host configuration for compatible SDKs and a
lease at least 30 seconds longer than the request limit. Its local synthetic
and ordinary CPU SDK checks passed; 107 tests ran, 13 of which were skipped,
plus separately recorded focused tests. Its operational margin is not a
guarantee that a database commit completes inside a lease. An 8 GiB SDK registry
budget is not a bound on total process memory. Measure and configure actual
host capacity before a trial rather than treating this one run as a guarantee.

The separate historical 1,653-message held-out cohort reported topic micro-F1
0.8763 and macro-F1 0.2134. The action head correctly labeled 316/619 versus
428/619 for an always-archive baseline. All six spam positives and all five
phishing positives were abstentions; there were no reviewed malware positives.
These are historical cohort results, not estimates of pilot accuracy. Define
and measure category usefulness and error thresholds on an appropriately
authorized independent pilot cohort before expanding use or enabling actions.

## Record before enabling real messages

The responsible operator records the following with private references where
they identify users or systems; do not put account addresses, messages,
credentials, private rows or weights in public Git:

- **Scope and accountability:** exact candidate hashes, installation, chosen
  owner-only or multi-user access, purpose, duration, accountable operator and
  rollback owner; a documented rights conclusion for each material component,
  use and unresolved source, with any applicable conditions.
- **Mailbox basis:** exact eligible accounts and their authority/opt-in,
  processing basis, permitted readers, shared-mail ownership, retention and
  deletion. The owner's direction to prepare FDFiles does not identify or
  authorize every third-party or shared mailbox.
- **Trusted operation:** approved issuer and installation binding, current
  signed status and validity, protected configuration and model files,
  trustworthy time, status delivery and revocation path, rollback handling,
  capacity, bounded inputs, cancellation and failure recovery. A synthetic
  issuer, HMAC receipt or self-signed fixture is not a production authority.
- **Integration and acceptance:** FDS-2006/FDS-2008 must verify the supported
  actual admitted model and FDFiles interface, account isolation, validated
  results, virtual navigation and failure behavior. FDS-2041 alone is not that
  integration acceptance. FDS-2005 records retirement of the unfinished Distil
  runtime; FDS-844/845 successor work remains open. CUDA testing is excluded
  from 1.0 by the owner's recorded direction.
- **Stop and recovery:** default disabled until configured; on missing,
  changed, revoked or expired authority, invalid output, capacity exhaustion or
  unhealthy service, stop classification, retain ordinary mail access and
  record recovery. Status is observed at poll boundaries; an undelivered
  revocation is not observable. No mail-content export to cloud or external
  classifier services, attachments, remote images or message-triggered tool
  execution.
- **Pilot evaluation:** predefined category accuracy/usefulness measures,
  accountable review of corrections, explicit stop thresholds and a dated
  re-evaluation before expanding participants or enabling automatic moves.

## Source references and verification limits

All paths below are in this repository unless noted:

- `Tasks/items/ai/FDEC-260-private-pilot-decision-package/evidence/private-pilot-decision-package-v1.md`;
  `Tasks/items/ai/FDEC-265-selected-classifier-synthetic-cpu-smoke/evidence/verification-v1.md`
  and `private-diagnostic-assessment-v1.md`.
- `Tasks/items/ai/FDEC-087-apple-silicon-mlx-training-handoff/evidence/`:
  `rust-evaluated-manifest-auth-v1.md`, `selected-handoff-receipts-auth-v1.md`,
  `selected-provider-source-roles-v1.md`, `selected-provider-source-rights-recheck-v1.md`,
  `selected-specialist-control-identity-v1.md`, `selected-specialist-train-source-lineage-v1.md`,
  `selected-calibration-scope-links-v1.md`, `calibration-source-bundle-search-v1.md`,
  `private-use-review-supplement-v1.md`, `selected-provider-current-review-boundary-v1.md`,
  `selected-review-field-comparison-v1.md`, `authority-lineage-2026-12-01.md`,
  and `mac-training-and-held-out-quality-2026-11-27.md`.
- The protected historical producer Git at commit
  `a795c96428ca7c818e472d707ac12592d84025f1`,
  `Tasks/items/ai/FDEC-104-audit-gemma-email-cohort/evidence/verification-v1.md`
  byte SHA-256 `56eec0c97aaad94ba5eeb2875c3ab403cfd717bad9af4ed3fd904656046c9102`:
  scoped assessment and its explicit later-check boundary.
- `training/baseline/MODEL-AUDIT.md`, `docs/legal/COMMERCIAL_USE_POLICY.md`,
  and the pinned Qwen and current Gemma terms linked above. Current source
  terms are not assumed to be identical to historical terms.
- FDFiles `Tasks/items/email/fds-2041-fdec-bounded-runtime-deadlines/evidence/`:
  `runtime-deadlines-v1.md` and its `runtime-deadlines-v1-correction.md`;
  `docs/fdec-managed-service.md`, FDS-2006 and FDS-2008 task specifications.

The evidence review is an engineering synthesis by project agents, not a
human legal opinion or a signed authorization. It does not replay private
rows, establish human reviewer identities or resolve every legal issue.
