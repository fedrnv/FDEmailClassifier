# FDEC-313 paired diagnostic build

On 2026-12-07 the bounded, isolated VPS stage completed the paired CPU build
and the pinned controller reconciled its retained terminal proof. Both the
default-deny binary and the private test-authorized binary were compiled from
the previously checked source and separately staged offline, locked Cargo
registries. The controller checked the build receipts, declared artifacts and
system tool identities before reconciling the unit. A separate private pin binds
the reconciled terminal for subsequent checks; the future case worker must
independently revalidate the inputs and build artifacts.

This was a build only: it did not run the selected model, classify messages,
establish model quality, authorize real email processing or constitute a
release. Retained detailed build evidence and protected identities stay on the
authorized VPS. The one earlier failed technical control remains retained and
is not treated as a successful run.
