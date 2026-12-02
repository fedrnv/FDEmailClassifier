# FDEC-022 source stat-cache negative check

On 2026-12-02, the build guard from the candidate at `9f74bd0` was exercised
against the task-owned pinned llama.cpp checkout on Windows. The source checkout
was initially clean. A tracked C++ file was temporarily changed without changing
its size, its original modification time was restored, and the task-owned Git
checkout was temporarily configured not to trust ctime. In this controlled
case, `git status --porcelain` reported no change, while the build guard
rejected the file because its raw blob hash differed from the pinned tree.

The original file bytes, timestamp and Git configuration were restored and
verified, and the task-owned temporary backup file was removed. This check
supports the need for the bytewise tree comparison; it does not prove safety
against concurrent mutation during compilation or qualify a model for use.
No email, trained model inference, public release or FDFiles activation occurred.
