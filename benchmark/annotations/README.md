# Private benchmark annotation workflow

Use this workflow inside the operator's access-controlled workspace after
verifying the [private intake](../../docs/benchmark/private-adapter-v1.md).
The private corpus carries annotations in the existing FDEC-095
[`annotation` and `action_assessed` fields](../../docs/benchmark/corpus-v1.md).
Use the same canonical topic, priority, security and advisory action labels.
This import placeholder records that a case has no assessments.

```json
{
  "annotation": {
    "schema_version": "1",
    "status": "unknown",
    "topics": [],
    "priority": "unknown",
    "security": {"spam": "unknown", "phishing": "unknown", "malware": "unknown"},
    "suggested_action": "review"
  },
  "action_assessed": false
}
```

An authorized annotator works from the verified redacted derivatives only. Use
[the annotation mapping contract](../../docs/taxonomy/annotation-mapping-v1.md)
for partial or uncertain assessments and keep action advisory. Supply only
enumerated canonical values in annotation fields. Keep source values, notes,
quoted text, message links and identifying context out of the annotations.

Write reviewed annotations into a new privately controlled corpus snapshot.
The operator should preserve the approved case set, exact derivative hashes,
and source and lineage evidence. An annotator's labels cannot change rights.
When modifications are needed, the authority holder reviews the new snapshot
and issues a fresh FDEC-095 authority bound to its exact bytes. Seal that
snapshot as `corpus.json` in its approved private workspace and independently
issue a current scope and pin for the `annotations` stage. Use fresh workspace
files to keep prior snapshots immutable while they remain authorized.

Run the adapter with the explicit `annotations` stage and the fresh pins.
It revalidates canonical metadata, current source and case decisions, coverage,
and the exact reviewed derivative bytes. The success code marks the checked
snapshot. Any subsequent consumer must verify the latest decisions and the same
snapshot before use, and limit access to the separately authorized purpose.
