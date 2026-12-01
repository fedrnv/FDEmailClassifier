# Native Windows: authenticated handoff and evaluation contract

On the owner-selected original Windows workstation, the signed handoff,
the owner transition, all nine return payloads and the exact clean producer
checkout `fd4d8fbf539862da2172ccf46509d3e9e19837c5` were authenticated in a
new owner-only directory using the native CPU receiver. The native owner record
binds the owner's earlier Windows decision to the exact handoff, return and
host. No corpus input was opened or evaluated for these checks.

An initial read-only copy from the stopped WSL virtual disk produced two files
whose hashes disagreed with the signed manifest: the source bundle and the
evaluation probe. The receiver rejected the bundle. This observation does not
establish whether the underlying disk or the read-only parser caused the
mismatch. The exact two files were recovered from the previously retained
private archive on the owner-authorized VPS, checked against the authenticated
manifest before use, and reverified after transfer. The untrusted copies remain
isolated for investigation; original media and archive were not overwritten.

The original producer's implementation hash matches the checkpoint context.
The checkpoint state matches its signed metadata, and the checkpoint receipt
authenticates with the consent authority. An initial diagnostic incorrectly
used the separate handoff key for that receipt and failed; the corrected check
used the checkpoint's consent authority and passed. The evaluation receipt and
both payload hashes also authenticated. No checkpoint decoder, PEFT model,
GGUF runtime or real email inference was invoked.

The signed producer generated `fdec-mlx-evaluation/v2`, while the newer
cross-host receiver initially expected v1 and correctly rejected that report.
The receiver now calls the exact authenticated producer's evaluation and
review checks. For v2 it must build the producer's reviewed inference contract,
verify the report against it, bind its digest into the export context, and
retain the contract in the private candidate. V1 continues to use its original
producer check, and unrecognized versions fail closed. The producer module is
loaded from authenticated source bytes with source rechecks before and after,
not from a potentially stale bytecode cache. This does not bypass current
consent, reviews, or the original input admission.

The exact producer's three `test_mlx_prompt.py` synthetic tests passed on
Windows with `.venv/export/Scripts/python.exe -B -m unittest discover -s
<verified-producer>/training/finetune/tests -p test_mlx_prompt.py -v`. Four
focused cross-host tests passed with `.venv/export/Scripts/python.exe -B -m
unittest discover -s training/finetune/mlx_tests -p
test_bound_producer_evaluation.py -v`; these cover exact source rechecks,
poisoned bytecode, v1/v2 dispatch, rejection of altered or unknown contracts,
and preservation of the reviewed contract in a synthetic private candidate.
An isolated native inspection using the corrected loader authenticated the real
producer's v2 report and independently called its exact `implementation_hash`;
both checks passed. It did not run full input admission or validate the actual
reviewed prompt contract.

The two changed Python files have these SHA-256 values after CRLF-to-LF
normalization: `training/finetune/mlx_return_training.py`
`e79e3aab5aeb5b13836eb490bf4d1eb0a736f79cd15ab67f76afab56abbe318a` and
`training/finetune/mlx_tests/test_bound_producer_evaluation.py`
`7c1d91aff47e6ba21883edfe47a806de81a40b27dbada4a91777918fa4f08e1e`.

The owner confirmed there is no newer signed authority and matching reviews for
the original 277-record inventory. Revision 10 omits its 54 historical test
records and binds a different inventory; omission is not proof of revocation or
an active grant. Current admission and full actual-return verification remain
blocked. No completed handoff, public model permission, FDFiles integration or
stable release is asserted.
