# FDEC-254 verification

Source candidate `e3ff18ca01cfb51000192366969662d2d938b14e`; developer policy 5.7 SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.

- `powershell -NoProfile -File docs/legal/test-runtime-inventory.ps1`: PASS.
  The isolated synthetic fixture verified the no-Cargo historical baseline,
  explicit rejection of empty and missing lists when Cargo.toml exists, the
  pre-existing missing-lockfile rejection and preservation of fixture input.
  The generated temporary fixture was removed by its bounded cleanup.
- Invoking `verify-governance.ps1 -ForDistribution` on the actual source:
  PASS, meaning the expected explicit empty-inventory refusal occurred before
  any cargo invocation. `git diff --check`: PASS before the source commit.
- Source review: the old baseline is explicitly historical, and a nonempty
  list does not claim complete audit or approval. No private data was used.

The full FDEC-047 audit remains open. A nonempty list may still be incomplete;
this guard is not a license audit and does not authorize distribution. Other
unresolved license/material gates remain in force. cargo-deny is unavailable
in this checkout; its separate license check was not claimed as passed.
