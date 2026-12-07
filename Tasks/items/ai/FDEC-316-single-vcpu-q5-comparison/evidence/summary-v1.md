# FDEC-316 one-vCPU Q5 comparison summary

On the owner-authorized CPU VPS, the selected Q5 Python diagnostic completed
two sequential 24-input short cases and one separate invented long-input case
with one CPU quota, one inference thread, 3 GiB cgroup memory maximum and no
swap. The synthetic gate and ordinary-wheel denial were first checked. Each
selected case was independently reviewed and reconciled; no selected case was
silently repeated. The five task units have exited successfully with empty or
absent cgroups, and the task's active marker is absent.

| Profile | One-CPU median | Retained two-CPU median | One-CPU vs two-CPU full-result matches |
| --- | ---: | ---: | ---: |
| Both general roles and security | 13.920 s | 8.696 s | 23/24 |
| First general role and security | 7.194 s | 4.519 s | 23/24 |

In each pair the one different result was in topics; all other fields and each
security wire field matched 24/24. This does not establish accuracy or identify
the cause of the differences. The one-CPU median was approximately 1.60 times
the two-CPU median in these separate short runs. They used different cgroup
memory caps and cache conditions and were not randomized or repeated, so the
ratios are observations, not production throughput guarantees. The small
synthetic dataset had no positive security findings and does not qualify
security effectiveness.

For the retained long example, the one-CPU Python request took 35.527 seconds,
with a sampled process maximum RSS of 2,190,760 KiB and a whole-cgroup peak of
2,819,543,040 bytes. Its adaptive retry and context restoration were observed.
The earlier two-CPU FDEC-314 long case used a different Rust harness and timer;
its 31.148-second child elapsed time is not a controlled one-versus-two CPU
comparison. No OOM or OOM kill was recorded in the one-CPU selected cases.

The 3 GiB cgroup cap was measured on a larger host, and includes verification
and file cache. These observations do not prove that a complete FDFiles
deployment fits a 3 or 4 GiB server, establish real-mail accuracy or authority,
or permit distribution or release. The earlier baseline's process and cached
bytecode provenance limitations are recorded in `baseline-wrapper-review-v1.md`.
Per-case resource details and independent reviews are in the corresponding
`short7-result-v1.md`, `short5-result-v1.md` and `long7-result-v1.md`.

Owned temporary Windows transfer archives from these synthetic checks and the
preceding FDEC-315 local run were removed after transfer; the protected VPS
evidence remains. Unrelated files and earlier denied cleanup targets were kept.
