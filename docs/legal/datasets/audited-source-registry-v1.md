# D011 audited source registry v1

The [machine-readable registry](../../../training/config/audited-source-registry-v1.json)
records exact revisions, audited artifact paths and hashes where available,
attributed author or uploader, declared license and hash-bound repository audit
evidence. The evidence records the applicable provenance, provider terms and
notice conditions. A license label alone supplies no admission decision.

| Source | Commercial training | Paid FDFiles inference | Trained-weight distribution |
| --- | --- | --- | --- |
| imnim multiclass | Denied pending provenance and generation-term evidence | Pending | Pending |
| weijianzhg triage seed | Allowed within the existing exact specialist-classifier audit | Pending | Pending |
| talby SpamAssassin | Denied pending sender rights and privacy basis | Pending | Pending |
| Sinabis 10K | Pending for D011 training. The separate review covers filtered whole cases and identifies further annotation, consent and split gates. | Conditionally compatible in the source audit. Exact downstream evidence pending. | Conditionally compatible in the source audit. Weight, lineage and notice audit pending. |
| Sinabis 10M | Denied pending full artifact and origin review | Pending | Pending |

The registry keeps the [FDEC-008 audit](audit-2026-11-20.md) and
[Sinabis reviewed-row audit](../../../training/augmentation/SINABIS-AUDIT-v2.md)
as the source of their original decisions. The former's existing narrow
training and evaluation path and the latter's separate preparation path retain
their respective scope and attribution obligations. In particular, retain the
seed's applicable Apache-2.0 notices and Sinabis CC BY 4.0 attribution and
modification disclosures when those inputs are independently used within their
existing decision.

The D011 planner requires affirmative evidence for all three purposes plus
an exact hashed artifact. Its checked-in catalog therefore returns
`insufficient_data`. Unknown optional candidates can be excluded while eligible
inputs or independent software work proceed. Codex-generated content is limited
to technical fixtures under the commercial-use policy. The controlled test
catalog simulates decisions in a temporary directory and creates no corpus.

Publishing a new registry requires reviewed purpose decisions linked to exact
source revisions and evidence. The checked-in registry and evidence are the
review boundary. Evidence hashes detect changes to the cited files and do not
establish a third party's rights. Source planning publishes no dataset, rights
clearance for model artifacts, or measured classifier quality.
