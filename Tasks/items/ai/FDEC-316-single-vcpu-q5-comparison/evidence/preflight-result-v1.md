# FDEC-316 ordinary-wheel denial result

The ordinary-wheel singleton control in `preflight-start-v1.md` completed
successfully. Its process gate, receipt, protected trace and records, strict
recount and systemd terminal were reconciled. The trace showed one general-role
guard denial before any marked native guard, tokenization, generation or
security call; it contained no full path, `SafeFallback` or retry. This is a
bounded denial control, not a result of selected-model inference or a grant.

The systemd and in-unit memory peaks were both 2,836,480,000 bytes; the in-unit
snapshot recorded zero `max`, `oom` and `oom_kill` events and 68,396 microseconds
for each pressure total. The unit consumed 230.504 seconds of CPU time including
preparation and verification; this is not the CPU cost of the rejection alone.

A separate read-only reviewer independently checked the gate, exact default
wheel binding, receipt, trace order, recount and successful empty-cgroup
terminal without running the model. The observed one-CPU quota and 3 GiB limit
do not establish production capacity. This control covers only the tested
general role and does not establish model rights, accuracy or effectiveness.
