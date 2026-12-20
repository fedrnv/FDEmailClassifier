# FDEC-333 retained topic gate preflight

The exact retained gate is pending. The published FDE source tested here is
`5facabdc18a2943da069706632a25d06dcc14cf1` (tree
`dc1ba1049ede8c1b11ed6f0e29a03a3861d1a837`). The read-only FDFiles source is
`3c206df464e07f7d69a6cea10037fec28d6ac92e` (tree
`e8e6971bda47452b358044a06cfbcadbb0b68ed2`). FDTasks 5.13 policy SHA-256 is
`195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a` and
repository rules SHA-256 is
`d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`.
The published projection has FDEC-331 and FDEC-332 Done, D014 and FDEC-333
Planned, and D015 Done. FDEC-334 still depends on this gate.

## Exact gate blockers

1. The supplied local inventory declares provider `833_step650`, model
   SHA-256 `7177e7cb16cfc4990b496e30ab8aaf2352372daf5b4f988c1b0c881d723f5734`,
   size 1,198,182,240 bytes, raw evaluated prompt SHA-256
   `09e43e81d3fab86b2f7f0de295f635479d0fddf62c33007c72970a02a89bc94c`,
   size 3,821 bytes, and canonical prompt SHA-256
   `656b249a8300dae15b8e7cfcfbd744b7e91dc4314644a73a2674b86f3267533a`.
   Inventory SHA-256 is
   `1d7ff2d9d67e41f77f88b9ded367efea25c33a02c9b581b9dc692fe58eabc983`.
   It lists private candidate preparation only. These are inventory declarations.
   The model and evaluated-prompt payloads were left unopened. No current,
   independently trusted reduced-package scope, grant, status, or rollback
   anchor was supplied or located in the authorized metadata. The FDS-2006
   December 18 qualification used an earlier full-package route and its local
   diagnostic grant was revoked. FDS-2124 records production authority scoped
   to a separate full-package manifest, descriptor, and installation. Its
   identity and purpose do not admit this reduced candidate.
2. The current published FDFiles host still calls `prepare_candidate` in
   `src/fdfiles/fdec_host_runtime.py:202-208`. The topic option supplies
   `model_roles=TOPIC_MODEL_ROLES` to this full-package API. No published
   `src/fdfiles` caller uses the SDK's `prepare_topics_candidate` entry for
   `fdec-topics-only-package/v1` under `fdfiles-private-topic-classification/v1`.
   A host route for that exact contract is required for the integrated gate.
   The published offline issuer in `src/fdfiles/fdec_authority_issuer.py`
   also fixes its grant purpose to `fdfiles-private-classification/v1`.
   These host and issuer paths were unchanged at FDFiles main readback
   `7f95a4cfdfec95c8b0240487a11f4ad5a5973e3d`.

Restart with the exact reduced candidate provenance and rights, an independently
established issuer key, current signed status and revision floor, and an
installation-bound topic-only v2 grant that binds the reduced manifest and
canonical evaluated prompt. Pin a published compatible FDFiles host and the SDK,
and use an operator-controlled local cache and staging boundary.
Evaluate the same exact candidate through prepare, start, submit, bind and read
with invented Inbox mail. Exercise the host's final publication fence and safe
unclassified fallback across revision or authority changes before closing the
gate. The imported historical receipts, full-package authority and synthetic
checks below cannot establish AC-01 or AC-02 for the retained candidate.

## Separate focused checks

Windows x64, PowerShell, CPython 3.13.17, Rust 1.98.0 (`88d9e12ae`) and Cargo
1.98.0 (`797e8a9bc`).

- `cargo test --locked --offline -p fdemailclassifier-core models::selected::topics::tests`
  passed five synthetic admission checks. They cover exact two-file bounds and
  immutable snapshots, altered or unavailable payloads, unexpected roles,
  language and path constraints, symlinks, and current role-scoped authority.

- The installed SDK was built with `maturin build --locked --manifest-path
  bindings/python/Cargo.toml --features synthetic-fixtures` and CPython 3.13.
  Wheel SHA-256 was
  `16d0bb4cea8a646ef19a1f17cad410afb4454c5e10290e2e01e0d6f023f38f2b`.
  An isolated Python smoke check verified the installed package and extension
  paths. It then used `package` and `prepare` from
  `bindings/python/tests/test_topics_runtime.py` with the pinned synthetic
  fixture SHA-256
  `734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6`.
  The candidate prepared with only model and prompt cache files. After releasing
  that candidate's slot, preparation individually rejected full-purpose grant,
  revoked status, and a missing model. The first attempt verified the one-slot
  limit but could not reach those rejection checks until the slot was released.
- Six synthetic FDFiles cases passed in 31.7 seconds with the same installed
  SDK wheel. Run `python -m unittest -v` on the following methods from the
  isolated FDFiles source root with its `src` on `PYTHONPATH`.
  `tests.test_fdec_managed_service.ManagedServiceTests` ran
  `test_v3_topic_profile_binds_and_publishes_to_its_own_category`,
  `test_v3_topic_profile_rejects_a_changed_message_revision`,
  `test_new_revocation_is_recorded_even_if_runtime_config_is_corrupt`, and
  `test_bad_configuration_and_private_start_error_leave_mail_usable`.
  `tests.test_fdec_preliminary_fence.PreliminaryFenceTests` ran
  `test_revoked_journal_status_denies_unrevoked_stale_context` and
  `test_stale_content_and_opt_out_never_publish`. The first run had two passes,
  two failures and two errors after Windows archive extraction produced CRLF in
  the hash-pinned classification schema. All six passed after restoring its
  exact authoritative Git blob (SHA-256
  `049add9a257a8fc5f9da370c3d61108434354c294205f025f4e06aab9577cf46`).
- A separate `maturin build --locked --manifest-path bindings/python/Cargo.toml
  --features native-cpu,synthetic-fixtures` first hit the Windows MSBuild path
  limit. A shorter target path got past configuration. The supplemental build
  was stopped before the native wheel completed. FDEC-332 retains the earlier
  completed synthetic native verification for its own published source.
