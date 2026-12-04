# FDEmailClassifier: proposed private FDFiles pilot decision

**Prepared:** 2026-12-04. **Status:** evidence-based draft for a responsible
decision-maker; no approval, signature, model admission or live activation is
issued here. The owner has already directed preparation of an FDFiles test;
this document makes that request actionable and does not ask for it again.

## Proposed decision

Prepare a limited, local FDFiles Inbox pilot for explicitly opted-in, eligible accounts,
using the selected FDEmailClassifier as an advisory category suggester. Show
virtual categories for human review and leave messages in their existing
provider folders. Failure, cancellation or disabling classification must leave
mail available and unclassified. Protect shared-mail processing and keep
reader preferences private. This first pilot measures whether the categories
are useful; it does not yet establish the quality needed for automatic mailbox
actions. The owner's requested automatic sorting outcome remains open.

Start real-message processing only after the rights, account and technical
conditions below are resolved and recorded by the responsible operator. If a
condition is unresolved, continue software work and keep the pilot disabled.
This proposal does not authorize public weight distribution. No CUDA check is
required for version 1.0 under the owner's recorded direction.

## Exact candidate and evidence

| Item | Established fact and limitation |
| --- | --- |
| Evaluated package | Manifest SHA-256 `c5c9711c7c0e2fb8155ca8337cccf50c16de0e2300179540e1af407c8f024689`; selected description SHA-256 `5406ce2eac1606d55371e0429e8fc820062c2887deb7c0456d7c1de5448c1249`. Treat these as one exact candidate, not an interchangeable earlier return. |
| Integrity | The recorded CPU review authenticated 39 package payloads. The Rust path authenticated the selected manifest and its description binding; both FDEC-215 and FDEC-223 historical handoff HMAC checks later passed. These checks do not establish current permissions or actual inference. |
| Base and lineage | The pinned Qwen3-0.6B base revision `c1899de289a04d12100db370d81485cdf75e47ca` has a recorded Apache-2.0 license. Historical source and report links support a bounded inference about the selected specialists' training source; later specialist calibration inputs are not fully traced. A base license or source label does not settle rights for the whole candidate. |
| Reviews | Consent revisions 1–10 and available review anchors were authenticated. The selected fits' historical review anchors do not equal the supplied current anchors, and 150 shared selected-fit test identities are absent from revision 10. Absence alone does not establish withdrawal. Available review records expire 2026-12-05 20:44:07 UTC; time remaining does not establish their applicability to another snapshot. |
| Scope of prior checks | Historical metric replay and synthetic runtime tests are useful evidence, but are not an end-to-end test of the admitted selected model on the supported FDFiles installation. HMAC verification shows the recorded key/bytes relationship; it does not identify a human reviewer or create a current grant. |

## Quality and proposed use

The recorded, distinct 1,653-message held-out cohort gave topic micro-F1
0.8763 and macro-F1 0.2134. The action head was correct on 316/619 reviewed
labels versus 428/619 for an always-archive baseline. The spam head flagged
0/6 reviewed positives and the phishing head 0/5; both abstained on all 11
positive cases. Malware had no reviewed positives and no decisions. These
figures describe the historical cohort and selected configuration, not the
future pilot population. They do not support claiming spam, phishing or malware
protection, or relying on suggested actions to modify messages.

For the pilot, retain results only as needed for its stated purpose, define
the retention period and eligible readers before activation, support opt-out
and revocation, and choose an accountable operator and rollback owner. Record
aggregate quality and user corrections without exporting message bodies or
credentials to public Git. Do not send mail contents to a cloud service, process
attachments or remote images, execute tools from a message, or log raw emails.
Set explicit acceptance thresholds and evaluate
them on an appropriately authorized, independent pilot cohort before expanding
the scope or enabling automatic actions.

## Conditions to resolve before real processing

1. **Rights assessment for the exact bundle.** An appropriately responsible
   person must assess commercial/private inference for the complete selected
   model, including the recorded historical source roles, generated content and
   incompletely traced later specialist-validation inputs. The project policy
   requires a documented check and fails closed on uncertain rights. Use the
   existing source audits, signed records and evidence first; the gap is not by
   itself proof of a prohibition, and a new archive or external lawyer is not
   automatically required. Record the reasoning and any remaining uncertainty.
2. **Actual mailbox authority.** Identify the specific accounts, responsible
   operator, required explicit opt-in and applicable processing basis. If the owner
   controls all selected mailboxes, record that scope; for shared mailboxes
   establish the relevant owner's authority and preserve reader-private
   settings. Keep sensitive account references in an appropriate private store.
3. **Technical qualification.** Complete the supported local FDEmailClassifier
   and FDFiles FDS-2006/FDS-2008 paths; bind an authorized exact model snapshot
   to an independently trusted issuer, installation, current status, validity
   and rollback handling. Verify the actual candidate and supported runtime,
   account isolation, input bounds, cancellation, revocation, failure recovery,
   retention and rollback. Synthetic tests alone cannot satisfy actual-model
   qualification. Distil replacement/removal remains in FDS-2005 and related
   FDS-844/845 successor work.
4. **Separate historical and publication gates.** The accepted FDEC-087 return
   path requires current authority and review for its exact original inputs;
   a private inference decision does not close it. Public model or adapter
   redistribution requires its own documented artifact-specific rights and
   release checks. Neither is silently granted by this draft.

The older signed reviews have the expiry stated above. Recheck their applicability
and currency at the time of any decision; do not extend or replace a signature
by editing files. An authorized alternative path, if established, must be
documented on its own merits and preserve applicable data and provenance rules.

## Decision record to complete when conditions are ready

The following fields are deliberately blank; their presence does not assert
that a person has approved them:

- Decision and date: approve the described pilot subject to the recorded
  conditions / return for further assessment / decline.
- Responsible person's role and authority; pilot and rollback operators.
- Candidate manifest and description hashes, installation and intended use.
- Private reference to eligible accounts, their explicit opt-in and applicable processing basis.
- Rights assessment, supporting source references and remaining limitations.
- Retention, access, quality thresholds, monitoring and stop criteria.
- Technical qualification evidence, review/expiry date and revocation path.
- Whether and when live activation is separately authorized.

## Evidence references

Classifier repository baseline: `e0d6574` plus this task's published result;
FDFiles integration specifications inspected at `2cf3c073`. Paths below refer
to the classifier repository unless marked FDFiles. Evidence is aggregate or
metadata only; underlying protected originals remain in the existing private
store and are not reproduced here.

- `Tasks/items/ai/FDEC-087-apple-silicon-mlx-training-handoff/evidence/rust-evaluated-manifest-auth-v1.md`
  and `selected-handoff-receipts-auth-v1.md`: exact candidate and historical
  receipt checks; the later receipt check supersedes earlier statements that
  the two handoff keys had not yet been verified.
- `Tasks/items/ai/FDEC-087-apple-silicon-mlx-training-handoff/evidence/selected-provider-source-roles-v1.md`,
  `selected-specialist-train-source-lineage-v1.md` and
  `selected-calibration-scope-links-v1.md`: source roles, bounded specialist
  training inference and incomplete later calibration lineage.
- `Tasks/items/ai/FDEC-087-apple-silicon-mlx-training-handoff/evidence/authority-lineage-2026-12-01.md`,
   `selected-provider-current-review-boundary-v1.md`,
   `selected-review-field-comparison-v1.md` and
  `selected-review-evidence-recovered-v1.md`: authenticated history,
  mismatched review anchors and limits of recovered evidence.
- `Tasks/items/ai/FDEC-087-apple-silicon-mlx-training-handoff/evidence/mac-training-and-held-out-quality-2026-11-27.md`:
  measured held-out quality and package inventory.
- `training/baseline/qwen-stock-v1.json` and `docs/legal/COMMERCIAL_USE_POLICY.md`:
  pinned base identity and separate commercial-inference/redistribution checks.
- FDFiles `Tasks/items/email/fds-2006-fdemailclassifier-mail-integration/TASK.md`
  and `Tasks/items/web/fds-2008-fdec-inbox-category-navigation/TASK.md`:
  local processing, privacy, category navigation and remaining integration
  acceptance. FDS-2006/2008 are successors of FDS-844/845.
