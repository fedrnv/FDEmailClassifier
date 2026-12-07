# FDEC-313 controller v2 checkpoint

The published FDEC-313 claim remains InProgress. Resume admission was
revalidated at published source `55e12d97a113caacb137a54b7c8857a6734e344e`
using the qualified native 5.6 entry point and the current 5.7 developer
policy. The new readiness record and acceptance event are retained.

The candidate controller implements fixed synthetic and private-preparation
profiles, one shared lock, separate intent/gate/proof records, and a
same-manifest synthetic prerequisite for a private start. It checks earlier
FDEC-313 units, cgroups and intent files in both task roots before a start.
Only two documented earlier synthetic failures are accepted, with their
specific observed terminal status; unknown failures or resource states are
refused. Names and status alone are not cryptographic bindings to historical
logs or invocation IDs. The private preparation switch remains disabled.

Private preparation now reconstructs the expected test guard from checked
source material and the pinned technical guard, and independently rechecks
source state and file bytes before writing the completion receipt. Its
reconciliation verifier binds the receipt, process identity, preparation
record and prepared bytes. Source provenance is checked within the isolated
service; consistency of a self-contained receipt alone is not independent
source authorization. Independent read-only review identified the original
guard substitution and earlier-unit gaps; both were fixed and tested. A
Windows test initially failed due to a test fixture variable being in the
wrong scope; the corrected test and focused suite passed. Synthetic fixtures
test both documented prior failure tuples, changed exit statuses, stale
intent, active/unknown cgroups, mismatched manifest, modified preparation and
the reconstructed guard; they do not prove model quality or rights.

Published source `b5ff759` was packaged without private inputs. The archive,
manifest, controller and entry SHA-256 values were respectively
`b6f43e7af4999cd1263c8ff2130e28623e713d75a4a88b71930475d4ab84a3b7`,
`3102997b0469f013f3c15502e96dd8bcc4979f3ea747c896b3e7566bfbcc49f9`,
`1bb1bc5272f1d54531045e16a7e7b916a5cd0e8fe51144f47352e4c41e9358a4`,
and `dd1ebb6f015fbbf2759ea1764556cc39b91374e4a10e679fecae09e00c4d5078`.
After independent pin verification, `fdec313-launcher-preflight-v2` passed
the live synthetic start, process/property gate and terminal reconciliation
on the authorized VPS. No selected weight or private preparation was used.
Changing the disabled switch changes the manifest and requires a fresh
synthetic qualification of that exact candidate before any private start.

The selected-model comparison, default-denial check, remaining adaptive
failure/cancellation controls, case runner, matched measurements and
independent recount are still outstanding. No real mail, inference in this
checkpoint, model redistribution, deployment, integration or release is
authorized by this result.
