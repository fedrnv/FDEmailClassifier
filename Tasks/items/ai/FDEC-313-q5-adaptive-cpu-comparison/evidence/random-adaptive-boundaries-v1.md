# FDEC-313 random adaptive worker controls

Published candidate `979df62` ran nine existing ignored adaptive-worker tests
individually using only public random technical Q8 fixtures and synthetic
adapters. It checked the exact test name and a one-test success summary for
each result; the runner pinned the executing binary and its source/fixture
checksum manifests before and after the suite. Local parser and Bash syntax
checks passed. An independent read-only review checked the exact names,
fixture configuration and result parser before execution.

The source archive, runner and parser SHA-256 values were respectively
`b0ba231e52a03facc4caa809933773526aa2532c15aace79ff57eb08d3b841d2`,
`3b76baa85ea6b16938b42a094c0eecabd3cd2e9484a0e035bd545b1411b1f420`, and
`a806143e4495aa83b394b22306d88693d792c0a23c6493c8541ad4fbade94285`.
Unit `fdec313-technical-boundary-v1` completed with nine of nine tests passed,
`Result=success`, `ExecMainCode=1`, `ExecMainStatus=0` and empty cgroup. Its
invocation ID was `6de111090f44461fa690e9198f734a5a`; the protected summary
SHA-256 was `84c7fe617e2d2c883db89eb7c9962a55b151df7936b268948fb41ab627a3dc97`.
Logs and summary remain on the authorized VPS.

These are worker tests, not selected-Q5 performance or accuracy results. Some
tests use a stubbed general output, and a reopen failure is simulated at the
worker boundary rather than proving every possible native C++ partial failure.
The parser checks each named test and its terminal status; it does not claim to
independently validate every emitted diagnostic trace. Private build, matched
selected cases and independent recount are still required.
