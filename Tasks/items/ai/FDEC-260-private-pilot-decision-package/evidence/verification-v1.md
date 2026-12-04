# FDEC-260 decision package verification

Candidate based on published classifier source `e0d6574` and FDFiles source
`2cf3c073`; developer policy 5.7 SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
The outcome is a draft package, not approval of a pilot or model.

## Focused local checks

- Manually compared exact candidate hashes, the 39-file and HMAC evidence,
  source-role and calibration caveats, signed-review expiry, 150-record
  historical boundary and held-out measurements against the cited published
  evidence. Verified all 12 referenced classifier paths and both FDFiles task
  paths exist in the inspected checkouts. Earlier unverified-key statements
  are explicitly superseded by the later authenticated receipt evidence.
- Compared the proposal with `docs/legal/COMMERCIAL_USE_POLICY.md`,
  `DEVELOPMENT.md`, FDS-2006 and FDS-2008. Explicit opt-in, local-only mail
  handling, virtual groups, shared-mail isolation, no automatic moves and
  separate private-inference, historical replay and redistribution decisions
  are stated. The document identifies a concrete decision and its missing
  conditions without asserting that missing identities mean withdrawal.
- Independent review by a separate model session inspected the document and
  relevant repository evidence. It identified the need to state mandatory
  opt-in, additional mail-content restrictions and the exact expiry source;
  all were corrected. A second review found no further concrete discrepancy.
  This is document review, not legal advice, verification of human identity,
  proof of authority or a test of a live installation.
- `gitleaks dir --no-banner --redact=100 <decision-package>`: PASS, no leaks
  detected after the review changes. Manual inspection found no raw emails,
  private record identities, keys, passwords or invented signatures.
- `git diff --check`: PASS before staging; checked again for the candidate.

The reviewed decision package's SHA-256 is
`ce458e93ebd36943961e08050ab651a712dc72eaf98e66fb168a52982fdea37c`.
Direct binary comparison confirmed the staged Git blob has the same bytes.
The historical review expiry is 2026-12-05 20:44:07 UTC; no assertion of
current applicability is made. Current model rights, mailbox-specific
authorization, qualified runtime, actual-model evaluation, integration,
activation and release remain open. No user archive is requested here.
