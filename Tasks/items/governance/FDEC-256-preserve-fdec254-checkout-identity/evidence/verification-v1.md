# FDEC-256 verification

Source candidate `6211df4522de61c696086d96afe55345bce9935e`; developer policy 5.7 SHA-256
`b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.

- `powershell -NoProfile -File scripts/validate_tasks/test-fdec254-proof-identity.ps1`:
  PASS on Windows PowerShell. The original mixed-EOL proof and a normalized
  clean clone validated. Changed proof, changed or absent event, wrong path,
  wrong digest and unpublished event were rejected. An existing catalog-based
  legacy binding also remained valid. The fixture clone was removed.
- The same command ran the actual native `repository.ps1` on the clean clone:
  PASS for 136 records, immutable history, graph, requests and hosted boundary.
  This is the changed candidate, not an unchanged retry of the previous failure.
- `git diff --check`: PASS before the source commit. The mapping checks both
  exact published Git blob identities and the canonical event and proof hashes;
  it does not rewrite or relax any other accepted record.

The native validator retains its previous 5.6 qualification. FDEC-255 remains
blocked pending its own affected clean-clone tests; FDEC-032 is not yet claimed.
No trained model, private mail, CUDA, deployment or release was used.
