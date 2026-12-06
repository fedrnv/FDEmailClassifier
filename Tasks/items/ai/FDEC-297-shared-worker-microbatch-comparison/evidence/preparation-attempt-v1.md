# FDEC-297 first preparation attempt

The first isolated preparation unit `fdec297-prepare.service` stopped with
`Result=exit-code`, `ExecMainCode=1`, `ExecMainStatus=1`, `ActiveState=failed`
and an empty `ControlGroup`. Its controller retained the uncertain-start marker
and private stderr under `/root/fdec297-microbatch-shared-20261206`; no source
copy, combined corpus, preparation result, build or inference output was
created. The unit failed before selected-model verification or copying.

The cause was an incorrect helper lookup: the FDEC-294 preparation module
exposes `load_old()`, and the returned FDEC-291 verifier exposes `load_common()`.
The new preparation and runner now follow the correct chain; a local mock test
reaches the expected unit isolation entrypoints. The original failed unit,
marker, code and stderr are preserved. A separate `fdec297v2-*` unit sequence
and new private directory are used for the changed candidate, with new code
bindings; no unchanged failed inference is retried.

An independent agent confirmed the failed unit's terminal state and the fixed
helper chain. It shares the workspace and host; this is not external review.
