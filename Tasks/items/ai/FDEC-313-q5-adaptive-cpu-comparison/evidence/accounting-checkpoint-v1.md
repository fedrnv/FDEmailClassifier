# FDEC-313 accounting and parser checkpoint

FDEC-313 remains InProgress. The selected-model cases, qualified launcher,
default-denial control, final aggregate and independent recount are still
outstanding; none of the material below is a release, model-use grant or
accuracy result.

The case-accounting code separates recorded errors, missing and duplicated
indices, invalid starts, unconfirmed traces and verified results. It retains a
validated prefix when a following request is unfinished. `case_complete`
describes only record and teardown completeness. `pairing_eligible` permits
matched wire comparison even when an explicitly counted provider fallback
occurred; `full_path_pairing_eligible` additionally requires successful native
execution for all three roles on every case. The caller must separately bind
the case-local corpus, protected inputs, complete terminal/resource proof and
the exact strict parser. Failed or partial adaptive openings remain errors,
not evidence of a complete retry.

The strict parser loader pins the previously qualified Python wrapper and
native extension by their existing SHA-256 identities, copies them to a new
root-private directory, rejects prior module imports and synthetic extensions,
and checks one valid and one invalid synthetic result. The first loader
preflight refused an older source copy because its Python file was group
writable. The corrected v2 used the previously verified 0600 FDEC-302 copy
with the same pinned bytes; `fdec313-strict-parser-preflight-v2` passed both
controls in an isolated clean process.

An initial accounting integration ran the real pinned parser against 24 valid
synthetic wire results and an invalid-schema control. Its first wrapper did not
check exact script inventory. The strengthened v2 correctly refused the 0666
permissions preserved by the Windows-created archive before importing code.
A distinct v3 input directory explicitly set the seven files to 0600; unit
`fdec313-strict-integration-v3` then passed the exact-inventory, pinned-parser
and accounting positive/negative controls. Its source archive SHA-256 was
`c49825a3f7be6e3e0eab8aa209176df6967664bba34eeb1b0f63b3c936ad5fe0`
and its exact input-manifest SHA-256 was
`e83d2eaace4088e8a984f56c9b9f4fe465f1b59d39639a7b0c4deb71288598a9`.
The failed v1/v2 attempts and private stderr files were retained. No selected
model inference or private output was involved in these parser controls.

Local synthetic `test_case_accounting.py`, `test_strict_parser.py` and
`test_private_prepare.py` passed 2, 1 and 3 tests respectively. The private
preparation implementation is intentionally disabled by
`LAUNCH_QUALIFIED = False`; its test verifies refusal before input access or
directory creation. Independent reviewers identified and helped correct
partial-result accounting, fallback classification, parser identity and
private-directory/exception handling. They share the workspace and did not
attest the VPS or establish rights.

Before enabling preparation, complete and independently review a hash-bound
launcher with pinned interpreter and imports, verified root-private paths,
actual systemd network/address-family and time-limit properties, bounded
resource enforcement, private error handling and negative tests for isolation,
inherited sockets and timeout. Re-read and bind the prepared guard and
case-local corpus before and after each eventual case. Preserve incomplete
attempts and reconcile unit identity rather than rerunning uncertain work.
