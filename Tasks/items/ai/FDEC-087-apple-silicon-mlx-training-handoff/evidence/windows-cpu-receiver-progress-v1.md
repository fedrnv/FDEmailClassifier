# Original-workstation CPU receiver progress

The owner selected the original Windows workstation for the return check. The new
receiver supports its Ubuntu WSL2 x86-64 CPU environment only when an external,
private confirmation binds that decision to the exact workstation, authenticated
handoff, return manifest and clean producer source. It does not create owner
confirmation or replace the original producer's training implementation and
data-admission checks. The adapter is copied to an owner-only temporary snapshot,
verified against the signed inventory and used consistently for comparison and
export. The original, same-host receiver remains the default.

On Ubuntu 24.04 WSL, with the Linux PowerShell directory first on `PATH`, the
following local synthetic suites passed: `test_full_receiver.py` (12 tests),
`test_handoff.py` (13), `test_receiver.py` (4) and
`test_return_provenance.py` (2). The first provenance invocation before the
Linux PowerShell path was set failed because it selected Windows PowerShell; the
corrected invocation passed. The new receiver tests cover unapproved hosts and
confirmations, tampered receipts and source, import isolation, a stable private
adapter snapshot, interrupted process cleanup and differing GGUF probe results.
They do not constitute an actual return acceptance.

The owner-provided authority ZIP was retrieved privately and its SHA-256 matched
`0311358f3205192d6bfbfafd337fee022530e636d991b8df38cc98ac3025d825`.
The three ledger revisions, current ledger and both review anchors authenticated;
the provided current ledger equals revision 3. Their original bytes were restored
only in the private producer data tree. The earlier formal return binds revision 2,
so the producer's existing current-consent check rejects that historical snapshot.
Separately authenticated later training materials contain revisions 9 and 10;
their relationship to the supplied revision 3 and the current reviews is not
established by the supplied three-revision history. No consent was rewritten or
revocation check waived. The full current authority and complete history remain
necessary before a qualified return can be attempted.

The CPU runtime preparation checked 47 exact Linux wheel files against official
package metadata and their SHA-256 hashes, and checked a separately obtained
CPU-only PyTorch 2.15.0 wheel. The audited local wheel observation record has
SHA-256 `8a84048442afe5d7046d315e051530e79e7aff2ee7f05cc5d10d95503c441f50`.
The PyTorch wheel contains its dependency notices and has no NVIDIA package
dependencies. Tokenizers and sentencepiece supplemental source-license evidence
is retained in the earlier FDEC-019 model-wheel audit. This documents local use;
it is not permission to redistribute model weights or datasets.

The 47 wheels and the CPU-only PyTorch wheel were installed offline with a
private hash-locked requirements file. `pip check` reported no broken
requirements. CPU runtime imports passed for PyTorch `2.15.0+cpu`, transformers
`5.23.0`, PEFT `0.22.0`, NumPy `2.5.5`, safetensors `0.8.0`, PyArrow `26.0.1`
and Unicode data `16.0.0`. An external private confirmation was recorded from
the owner's existing Windows selection; the actual handoff and return envelope
authenticated against it on this WSL2 workstation.

The first isolated actual-return invocation rejected before admission because
the producer baseline directory was missing from the isolated import path. No
export was created. The import transition was corrected to include the verified
producer baseline and evaluation directories, and its synthetic test was extended
to cover both paths. The subsequent isolated invocation reached the producer's
training-input admission and was rejected there; no export was created. The
separate original current-consent check identified the revision-2/revision-3
mismatch described above. These invocations are retained as failures, not passes.

No corpus inference or model publication was performed. The formal return,
FDFiles integration, model quality and stable release remain open.
