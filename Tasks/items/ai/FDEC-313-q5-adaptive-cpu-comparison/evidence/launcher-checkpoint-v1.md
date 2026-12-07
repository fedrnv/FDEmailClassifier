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

## Standalone isolation controls

Published commit `86a847d` supplied a new isolated-control source set. Its
archive, bootstrap and source-manifest SHA-256 identities were respectively
`1b5d15a612ce007f56f361641fb5151123d573f0393890a9acf51db93b007788`,
`af0432cdbbfa15ce93567e4f05b18ead1f03b4a8b21c193044e6dea9b75fa6de`, and
`b18e7edb5c34b78bb288f3fd27fdd6d26509ca2e7c6e2fe8f4a600f36223cf0f`.
Pins were checked before the synthetic code ran. The bootstrap verified the
exact private, pinned import inventory before loading the probe; it does not
call private preparation.

`fdec313-isolation-controls-v1` completed successfully in a private network
namespace with the bounded systemd resource settings. It checked the selected
socket families using stream, datagram, raw and sequential-packet types,
detected an intentionally opened AF_ALG socket as an inherited descriptor,
and passed again after closing it. Separately,
`fdec313-isolation-denied-v1` confirmed refusal with the shared network
namespace. Both units recorded successful terminal exit and were stopped.
The first invocation used `systemd-run --wait` with `RemainAfterExit=yes`, so
the caller remained waiting after the unit had exited successfully; the unit
state was checked and stopped explicitly before the caller returned. It was
not retried. Local mocked tests also cover unavailable sockets, unexpected
socket access, inherited sockets and gate timeout. `EAFNOSUPPORT` proves only
that the attempted socket was unavailable, not which mechanism denied it;
the systemd address-family property is verified separately by the launcher.
The private preparation switch is still disabled.

## Independent preparation-scope review

An independent read-only reviewer found no specific prohibition or missing
external document in the available project materials for closed preparation
of the test-only guard and invented corpus on the authorized VPS. This is a
limited engineering assessment, not legal advice, production authorization or
an independent examination of every primary rights document. It does not
permit inference, real or historical mail, redistribution or deployment.
The reviewer confirmed that the current launcher is synthetic-only and that
private preparation requires its own pinned, isolated, gated and recoverable
controller before the disabled switch may be changed. The reviewer did not
read mail, execute the model, run VPS commands or modify files.
