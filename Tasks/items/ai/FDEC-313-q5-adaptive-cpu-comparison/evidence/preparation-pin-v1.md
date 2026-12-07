# FDEC-313 preparation and technical-evidence pin

Published `00326af` supplied the preparation pin capture script, whose
SHA-256 was `21ee638242c6e4cac791b600f692c24666ef6ea3c603d2c0b6cb66477c41f398`.
It ran once with a pinned Python interpreter and clean environment on the
authorized VPS. Under the existing controller lock it checked the preparation
unit was stopped and its intent and cgroup absent; it checked the prior
technical-positive unit's exact successful state and invocation, verified
the retained preparation gate/receipt/terminal relationships, rechecked
unit state, and wrote one root-private pin. The earlier capture script was
transferred but not run. The pin and protected identities are not published.

The pin fixes the retained terminal proof and the technical output manifest as
they existed at capture time. The technical manifest is a first-observed pin
of root-private files, not an independently authenticated historical snapshot.
Before a private build, the checked-input code must revalidate current model
provenance, reconstruct the guard, verify the pinned preparation chain, verify
the technical logs with the exact pinned parser and compare the complete
source tree; it must repeat relevant checks after the build. An independent
read-only reviewer checked the capture and parser binding and identified this
trust boundary. No model inference, real mail or distribution was performed.
