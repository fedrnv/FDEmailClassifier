# FDEC-313 private-preparation controller candidate

After the live v2 synthetic qualification, this candidate enables the private
preparation implementation and advances the code directory and synthetic
unit to v3. A private start through the controller requires the v3 synthetic
gate, artifact and terminal proof bound to the exact same source manifest.
The private preparation entry point also rechecks the process-bound gate after
its own isolation checks and before reading private inputs; a direct invocation
without that gate fails. This protects the controlled task workflow, not
against arbitrary code running as the trusted root user.

Local task synthetic tests and Bash syntax checks passed for the candidate.
They cover missing or invalid gate, changed or substituted prepared guard,
private receipt identity, prior active units/cgroups and partial stages, plus
the two documented earlier test failures. An independent read-only reviewer
found no further concrete blocker before a new synthetic v3 run; the reviewer
did not execute the unit or establish model rights. This candidate is not yet
qualified on the VPS: run and reconcile the v3 synthetic unit on exactly the
published candidate and manifest before starting private preparation. Any
change to bound code requires a new candidate and synthetic qualification.
