# Selected specialist historical training-source lineage

At published classifier base `9bf0a503efb7dd5516c393ce02711c5c10b24bfe`, the
owner-supplied, previously authenticated FDEC-223 producer source bundle was
examined read-only at commit `a795c96428ca7c818e472d707ac12592d84025f1`.
This continues `selected-specialist-control-identity-v1.md`, which matched the
selected head weights to FDEC-161 and FDEC-181, without assuming that later
scope counts imply different fitted weights.

The recorded and code-checked links are:

1. FDEC-110 reports that its whole-source grouped selection assigned 19,775
   training candidates to the Gemma source. Its selection identity is
   `ae63e825fa680682257e0380c0461e686575b812534e2424441d3ec0a1ef8bcb`;
   the historical verifier checks source identity and a single role per source.
   FDEC-110's specification identifies the approved Gemma source projection;
   FDEC-104/105 identify the pinned `Kamisori-daijin/email-datasets-20k` source.
2. FDEC-180 records the same selection digest. Its historical join checks all
   included old and new supervision against that selection's train role; its
   report says no conflicting cells were removed. The resulting target digest
   is `9f67336430235872cc35b27cd2af9b36bcc57bcc9cf1af56cc946c29d1a1cf44`.
3. FDEC-181's fit code checks that target digest and its original selection,
   then selects the 486 spam training targets. Its reported fitted weight
   matches the selected package's spam head.
4. FDEC-161's phishing fit uses the same historical training-reference
   collection and FDEC-160 active-label report that FDEC-180's join includes
   and checks against that original train role. FDEC-161 reports a 771-record
   fit whose weight matches the selected package's phishing head.

Together these accepted historical reports and the linked source code support
the inference that the training texts of both selected specialist heads came
from the same Gemma-source selection as the general providers. This is a
bounded historical-source inference, not an independently replayed comparison of
the 486/771 private training rows or proof of the identity of a human reviewer.
Later calibration inputs and their source scope are separate and have not been
fully traced here. Historical grants, current consent, applicable model-use
rights, model quality and permission for FDFiles remain separate questions.

Read-only inspection used an owner-protected local script, SHA-256
`d528451d155943f9b9415148c250319d1c7f49a28954ad9faa446548edcb6c13`,
invoked as `python -B <protected-inspector> <verified-producer-git-dir>`.
Nine static report/code link checks passed. The script reads only selected Git
objects, prints hashes and booleans, and does not replay the records, verify a
new signature, load weights or execute a model. Important source-object hashes:

| Historical source file | SHA-256 |
| --- | --- |
| FDEC-110 `verification-v1.md` | `8c7774b50fda624f50a889e0212e2b929eb2f908f3cfb083a056773ba5eedcb4` |
| FDEC-110 `verify_selection.py` | `3a0a622f8572d0ddb508f12842af9bc0bbbbaffd28718c494a5789fff4e37861` |
| FDEC-180 `verification-v1.md` | `a22bfb59de04ebe3c482e11a7ad38fba066665f3d8631d759e1cd87621a991af` |
| FDEC-180 `security_supervision.py` | `fd1b6c891532757faaf50f54dd02238b1e176f22ce9d8e0fd214d0ea721be8dd` |
| FDEC-161 `active_phishing_refit.py` | `9bb7e676c94b92db47d5f950b51e74d587aed79bb5baa198a2b307d8ba399f1b` |
| FDEC-181 `refit_spam.py` | `1ad28fb01b1c838b025ded5f416d7236c9879540ad3df0ab954de532f28b9dd2` |

No input identities, message text, labels, secrets or model payloads were
printed or committed. No task closure, actual-model inference, CUDA, FDFiles
activation or release is claimed.
