# Independent agent review of the private provider comparison

At the owner's request, the separate `synthetic_rights_review` agent session
reviewed the scoped private operation, implementation and results. The agent
shares the project workspace and VPS, so this is not an independent legal,
organizational or infrastructure audit.

The reviewer compared the probe's constructed prompt with the current
`evaluated_prompt` implementation, checked the exact prompt descriptor, source
versions, corpus binding, CPU features, mapped libraries, OpenMP settings and
live unit resource and network limits. It confirmed the initial interrupted
generic-backend attempt was retained separately and the replacement backend
differs materially from the production build. It also checked the controller's
missing/corrupt-report tests. The VPS root and system libraries remain trusted.

Independently of `aggregate.py`, the reviewer parsed the six protected binary
files and called the checked shipped `_native.validate_result` directly. It
verified all case, output and common-corpus digest bindings and root-only file
permissions; all memory max and OOM counters were zero. It independently
recomputed all 96 completion/schema outcomes and all four comparisons, and
confirmed every field exactly matched the protected `aggregate-v1.json`.
The counts appear in `verification-v1.md`; individual inputs and results were
not disclosed.

The reviewer noted that this is a low-level synthetic comparison using a
changed AVX2/OpenMP backend, not the full SDK or production guard, a real-mail
accuracy or recall evaluation, a security guarantee, a model-rights clearance
or deployment admission. A host or privileged adversary is outside the
measurement's trust boundary.
