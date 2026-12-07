# Synthetic launcher checkpoint

The FDEC-313 resume admission passed with the qualified native 5.6 tooling;
its local evidence and event are retained alongside this checkpoint.

A synthetic-only, one-shot controller now records durable launch intent,
checks the live systemd unit and invocation identity before releasing a
bounded gate, and reconciles terminal state and cgroup occupancy before
clearing intent. Unknown and failed states retain evidence. Its entry point
requires externally pinned published source and a clean environment before
Bash starts. The private preparation switch remains disabled.

All task-local Python synthetic tests passed on Windows. An independent
review found no further concrete blocker in the synthetic path and identified
the external entry-point pin and clean environment as requirements for the
real synthetic-unit check. These tests and review alone do not qualify a real
unit or authorize access to selected weights.

## VPS synthetic-unit result

Published commit `04946db` supplied all eight controller/service modules and
the entry script. The separately generated source archive SHA-256 was
`0214028c5ffed0718e002483f657ddb34d13fa7284e2a4551a8ae35cbf95587d`;
its independently supplied manifest, controller and entry SHA-256 values were
`76787cee992d5806e4a36274ae1ffade17583eb9f8fed3118371c32c13702254`,
`cd26cc6fcf06a1c0e88723a2cf86f203bd24f2662d992d29d53fa1fb19375b2f`,
and `4d678315cea5db10118f7f1ac2cbf920e2b15e1e1ac5ceb216ec2c67bf0e5a09`.
The root-private extraction permissions were explicitly set and the three
pins independently checked before starting Bash with a clean environment.

The one-shot `fdec313-launcher-preflight-v1` synthetic unit was released
only after its live properties and process identity passed the controller's
checks. The service verified its own isolation and matching gate, wrote its
synthetic completion record, and the controller verified terminal state,
recorded durable proof, stopped the unit and reconciled the intent. No
selected model, real mail or private preparation was accessed. The private
switch remains disabled. Further negative isolation checks and a separately
reviewed controller for private preparation remain necessary before that
stage can be enabled.
