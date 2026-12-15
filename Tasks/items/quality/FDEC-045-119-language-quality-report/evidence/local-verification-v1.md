# FDEC-045 focused local verification

- Evaluated source `3e2563bec4ab93929ad745523f813b5a634ab7c9`.
- Published ownership claim `e4c233aa50f181092de944823721c331828a9758`.
- FDTasks 5.13 policy SHA-256 `195a4095c649398fadd7d828f3e0c8f077dac12c91af41b9618daab1a0e3fe8a`.
- Repository rules SHA-256 `d1abca11d247744641ac9a6e034f7b13bf20c22d709d5902f70cd1851a94bfe8`.
- Windows Server 2025 Datacenter x64, build 26100, enabled Administrator, CPython 3.13.17, Git 2.45.1.windows.1.
- Project-pinned technical metric oracle SHA-256 `263edd2a7eebca51781a929536133f4fe226eb3e5fba6be16744bbd1e6131c97`.
- Roster SHA-256 `dbdac6a8c28c786f7d34c32b68123cb0e077bc251e78a0a9014d0623a1c6c7d0`. It maps the upstream Qwen3 launch entries to exact language tags. The source and interpretation are linked in the scope documentation.

## Acceptance

`python -B -m unittest discover -s training/eval/languages -v` passed five
tests in 35.407 seconds.

- **AC-01 PASS.** The CLI produced all 119 unique roster buckets. In the
  absence of evidence every metric was null and every status unsupported. The
  unmeasured report SHA-256 was
  `f07c268b5a371a6f0240847ed3145639fb7d478b992cb20d0738da665f125b8d`.
  Repeated oracle CLI runs produced byte-identical reports with SHA-256
  `c0d25bea95d81b3dacaed8ceecc2419f3d26a104375ed3b2d8a9a51d6aab026a`.
  The evaluator's existing arithmetic gave 4/5 and 8/11 topical micro F1
  for the two technical buckets. All 119 model-quality statuses remained
  unsupported. The normal measured-input parser, receipt and pin path
  projected an explicitly synthetic structural test double to two experimental
  rows and zero verified rows. A mock approval in the pure projection test
  qualified only its exact artifact and measured tag. Reports omitted the
  source path and sensitive provenance fields.
- **AC-02 PASS.** Missing directory inputs, missing independent pin, mismatched
  pin, invalid JSON, duplicate keys, invalid receipt, incompatible fixture
  scope, occupied destination and an unmatched tag produced explicit
  rejection. The tests compared every file in an accepted destination byte
  for byte and verified a rejected new destination remained absent.

The existing evaluator check
`python -B -m unittest discover -s training/eval/tests -v` passed its nine
metric and CLI regressions. Its separate upstream admission integration test
could not start because this interpreter has no PyArrow installation.
The new adapter reuses evaluator identity and refuses to replace evaluator
admission. It was checked with synthetic metadata and a structural double.
No model was executed, no private or licensed corpus was accessed, and no
actual quality decision or measured evaluation was produced. Actual measured
use still depends on the existing data and model admission, current independent
review and protected evidence. Public benchmark v1 disclosure remains limited
to its existing schema.

The staged change was inspected and `git -c core.autocrlf=false diff --cached --check`
passed before the source commit. All confined test fixtures used
`TemporaryDirectory` cleanup. No task-owned `fdec045-*` test directory
remained before the source commit. The detached worktree is removed by normal
Git removal after published closure readback. The original owner worktree and
other task artifacts were outside the edit and cleanup scope.

The parent reviewed the draft publication boundary and requested direct
parser/CLI checks, which passed on the published source. The independent
development-Epic acceptance review remains a separate D007 task.
