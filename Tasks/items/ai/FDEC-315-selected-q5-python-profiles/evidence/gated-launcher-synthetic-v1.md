# FDEC-315 gated launcher synthetic control

The published bootstrap and initial supervisor were copied to the private VPS
and checked against their local SHA-256 values before a synthetic gate control.
The bootstrap was `b613a147dc63ef2c84ab62c699978918ee2b8af8fe90218dcfad8269ca7e5a69`;
the initial supervisor was
`af5729949caa057507d96a04cbae46e2fc9f55da30afddcdfeaf8d1350f8996d`.
Unit `fdec315-case-selftestgate-v1`, invocation
`59fd603f7d514adb9ea20543e04c3ea6`, passed its live gate and completed with
systemd `Result=success`, `ExecMainCode=1`, `ExecMainStatus=0` and no remaining
cgroup. The terminal memory peak was 52,236,288 bytes. The supervisor verified
its process-bound receipt and reconciled the private active marker.

This control used the installed diagnostic interface and invented in-memory
fixtures. It did not load selected model weights or process real mail. Its
successful gate applies to the bootstrap above and the tested launch path;
later changes to supervisor prerequisite checking must be evaluated separately.
The private gate, receipt and terminal files remain on the authorized VPS.
