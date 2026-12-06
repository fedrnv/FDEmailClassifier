# Preparation attempt reconciliation

The first isolated `prepare` unit exited with code 1 before source extraction,
corpus copying, building or inference. Its retained error identifies an
incorrectly translated name for an FDEC-298 terminal proof: the predecessor's
actual name is `small`, while the new harness requested `baseline-short`.
The failed unit has no remaining cgroup. The original source archive, start
record and error log remain in its root-private directory on the authorized VPS.
No case was run and no model was loaded by this attempt.

The correction restores the predecessor's original proof name and adds a local
regression check. A new private directory and unit namespace are used for the
corrected attempt; the failed attempt is not overwritten or treated as complete.
