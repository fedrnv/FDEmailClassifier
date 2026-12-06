# FDEC-283 preflight recovery

The first technical matrix stopped before loading a model: the authorized VPS's
CPython 3.13 environment did not expose `os.memfd_create`. The same environment
also lacked the Python `fcntl` seal constants. The failed unit and controller
records are retained in the protected VPS task workspace. No selected-model
inference occurred in that attempt. The changed runner calls Linux libc
`memfd_create`, uses the Linux seal constants when Python does not expose them,
and checks all required seals before using a snapshot. On that exact CPython
3.13 environment, `test_seals.py` passed two tests covering identity and size
rejection, write, shrink and grow denial, and close-on-exec. A separate agent
reviewed the compatibility change.

A read-only reviewer initially loaded the private Python extension with the
VPS system CPython 3.14 rather than its matching CPython 3.13 environment. It
crashed before loading a model; Apport created or updated a root-owned crash
report that could contain invented test text. The reviewer did not inspect or
remove that system report. The changed harness checks the interpreter version,
disables core dumps and uses the matching protected environment. In a separate
3.13-only check the reviewer confirmed that all 24 invented inputs pass normal
field preparation unchanged and without truncation; the harness independently
requires this condition.

The first technical LoRA files were generated from a pinned source tree that
contained an existing Python bytecode cache, so they are not used as evidence.
The revised generator uses a separately verified source-only copy and created
new v2 technical fixtures. Earlier build variants, the first receiver path
failure and protected transient artifacts remain recorded on the VPS.
