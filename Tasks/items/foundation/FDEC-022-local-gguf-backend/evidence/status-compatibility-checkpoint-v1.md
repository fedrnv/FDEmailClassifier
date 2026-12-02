# FDEC-022 status compatibility checkpoint

Published implementation source: `d0d9f9d359c0f4660c5d5d37eb7d3a7a3e881121`.
The executor ran `scripts/validate_tasks/repository.ps1 -AsObject` to check
closure and it failed with `Ambiguous status transition`. The current native
validator recognizes `InProgress` in transition prose, but seven immutable
published FDEC-022 events use the documented 5.7 spelling `In Progress`.
This is an executor error and the recorded events must not be rewritten.

The affected paths are in this task's `events/` directory. Canonical identities
below use `Get-IdentityHash` from `scripts/validate_tasks/identity.ps1`:

| Event filename | SHA-256 |
| --- | --- |
| `20261202T072929718Z-codex-status-changed-3e011a63.md` | `f72a9074e99bcc78dc57ea2a6e0808de941533a8279133eaae488e8f0373f82a` |
| `20261202T082744382Z-codex-status-changed-42de6e87.md` | `2ce1a9b042942c1a9379d47d315f79d552c041c3bbb0df7d80d9649b1e8efdd1` |
| `20261202T085039756Z-codex-status-changed-6ec5d157.md` | `2cce88c11df45edcff3a1a1812ee3419427a8b0dceae74dceb1d04b04f4d5744` |
| `20261202T085848626Z-codex-status-changed-d4b91c76.md` | `cff9c46fd1985a8c73ef858622b9b2c98acd736746b3ddba28ba92e220ea8ccc` |
| `20261202T090439846Z-codex-status-changed-08a3e77f.md` | `d67a11e1ccaaea1d8f4dea511b885dfaabd4596dceb237416b0caedf4daa1727` |
| `20261202T091820000Z-codex-status-changed-9319276c.md` | `fc963994977f22c8325013e16594af49f39ba9e99cca9937ad02e6cf21f11d26` |
| `20261202T093843000Z-codex-status-changed-91adc68b.md` | `f9d174b28ed5da40133f84207d9a4eb415e90b0923b041e0106a938448e5d28c` |

Do not close FDEC-022 or assume the native validator accepts the owner-directed
D003/D004 scheduling exception until those boundaries have been separately
resolved. A focused S001 process correction can add hash-bound read-only
compatibility for the exact accepted events and test that changed or unknown
events are rejected; any additional admission change must preserve the owner's
explicit exception and the separate Epic/release gates. The validator must not
be represented as globally qualified for FDTasks 5.7 merely because this exact
compatibility is repaired.

Next action in a new task-scoped turn: refresh authoritative state, create and
publish a bounded S001 Correction and its claim, then implement and test the
minimal compatibility fix. After that, revalidate FDEC-022 closure or continue
the separately admitted registry work. Windows and the authorized Linux fixture
environment remain available; no private documents are needed for this repair.
