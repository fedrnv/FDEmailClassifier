# FDEC-291 private selected-Q8 guard verification

## Result

The exact selected Q8 base and both adapter files identified by the original
authenticated manifest were exercised through the FDEC-289/FDEC-290 shared
Rust bridge on one newly generated artificial input. The original F16 source,
Q8 derivative and conversion/inspection evidence were rechecked against the
protected FDEC-267/283/287 records before and after each case. The bridge used
separate synthetic test-only signed grants; they are not current production
authority. No actual or historical email, training, Q4, CUDA, pruning, service,
deployment or model distribution was involved.

| Observation | Ordinary build | Explicit private tuple build |
| --- | ---: | ---: |
| Expected role guard denials | 3 / 3 | Not applicable |
| Safe invented input accepted | Not applicable | 3 / 3 |
| Special marker cases rejected | Not applicable | 81 / 81 |
| Wrong purpose rejected | Not applicable | 3 / 3 |
| Invalid span rejected | Not applicable | 3 / 3 |
| Cancellation observed | Not applicable | 3 / 3 |
| Unadapted security features before/after adapted contexts | 1,024 finite, equal | 1,024 finite, equal |

Both cases rejected swapped and duplicated adapter lineage during candidate
preparation and released the snapshot budget. Those rejections occurred before
the native guard; they are not direct native tuple-swap tests on these weights.
FDEC-290 separately tested native tuple swaps with a random technical model.
The 81 marker cases comprise all 27 known markers across the two general roles
and unadapted security role. The valid synthetic sample included Unicode.

The individual test took 5.984 seconds in the ordinary case and 5.935 seconds
in the private case. Child peak RSS was 1,284.4 and 1,284.5 MiB; cgroup peak
was 1,335.8 and 1,336.2 MiB respectively. These are single warm-cache VPS
observations at the default 512-token context, covering guard checks and
technical features, not generation, a complete classifier, entire service,
throughput or a capacity guarantee. Both cases reported zero memory-max, OOM
and OOM-kill events.

## Provenance and checks

The published source baseline was claim `5d7465a`. Its task-owned Git archive
SHA-256 was `e3aa5fa6c9a16c258d6f25329f56a93273b4ec313f70f012edbcf127a07dfdf5`.
An isolated source copy received only a hash-bound `cfg(test)` span observer
and test file; the production source was not modified. The complete archive
inventory, overlay, original manifest/description, source and copied model
bytes, exact adapter/role list, Q8 metadata, private builds and artificial input
were rechecked around the cases. Private lists, model identities, payloads,
individual outputs and native logs remain on the protected VPS.

The [scope assessment](private-scope-assessment-v1.md) was separately
reviewed against available project materials; that review is not an external
legal opinion. One root-private systemd case ran at a time with a 9 GiB memory
limit, no swap, at most two CPUs, a 128-task limit, private network namespace,
restricted address families, no inherited sockets, protected filesystem and
bounded runtime. The controller used a shared lock, durable start intent and a
verified ordinary-build control before the private case. Both terminal states
were checked successful with empty cgroups and retained as private proofs.

- The isolated Python `-I -B` bootstrap, all diagnostic Python syntax checks and
  Rust probe formatting passed. Symlink and hardlink source-overlay attacks were
  rejected without modifying task-owned canaries. A separately created
  unexpected Cargo configuration was rejected, then the original source was
  restored and reverified. Three controller negative controls confirmed that a
  missing default proof, concurrent lock and unresolved start intent prevent
  launch. Default and private builds scanned for exact protected model
  identities: none were embedded in the ordinary binary and all three
  qualified identities were present in the protected private binary.
- An independent model session wrote and executed a separate root-private
  recount in an isolated CPU unit. It checked terminal proofs, empty cgroups,
  source and derivative provenance, staged copies, private/default binaries,
  logs and aggregate counts without rerunning the model. The corrected recount
  passed; its aggregate report SHA-256 was
  `665ed00b3b318c53addeef190521637c63dc1d366a7bfa0a6d9cd74fb2cc5a5d`.
  The exact executed recount source SHA-256 was
  `fceda5d6bf5129ddc81a9e1c36bba66fc27c9ddc2b2e331a7826d91abd31b0d4`;
  the published copy removes one trailing blank line and is otherwise identical.
  Its unit was collected, so no separate terminal-proof JSON exists for the
  recount itself; the independent session observed exit zero directly.
- The first isolated bootstrap failed because archive extraction had made
  task-owned source directories group-writable; their permissions were hardened
  before the successful check. The first independent recount failed because it
  incorrectly required owner-only permissions on the public-code archive; it was
  mode 0644 inside an owner-only directory. The reviewer corrected the recount
  to check owner, link count, no group/other writes and exact archive hash; the
  v2 recount passed. Neither failed control was a model-inference retry.
- After verifying a matching retained VPS archive, the task-owned temporary
  26,019,840-byte archive created on drive C: was removed. Original and other
  users' files, including previously denied cleanup targets, were preserved.

The results establish only observed guard and context behavior for these files
and this invented input. They do not prove security accuracy, model quality,
current consent, prompt binding, production admission or permission to process
real mail. FDEC-280 previously found one synthetic Q8 spam change from unknown
to clear; the separate Q4 invalid-output and phishing abstention-to-clear
findings remain. No inference-quality or security protection conclusion follows
from this diagnostic.

## LF-normalized diagnostic source SHA-256

| Script | SHA-256 |
| --- | --- |
| `apply_overlay.py` | `27909a42284487ff0b68ecaf0ef096e411debe5eb2d7a81bc7cbc810245a5466` |
| `bridge_probe.rs` | `166ebe463495dbafa986ab334a9bfeccd2f6d2ee8fe019e24437bdf870dc63b7` |
| `build_private.py` | `d06cb785756bbb7d39c454b2384c40296fe2c0bbbc54d4dd4e22b3c740532176` |
| `controller.py` | `d85f0f932d9adbe7d01b6fa1f8c258e7b9666eed63d35d3853d5ab1c5f996d61` |
| `independent_recount.py` | `555a18ff326d22337b60d3071d3bf4f3e534264637d5dda8497de856126b3eb5` |
| `prepare_private.py` | `d432e5d8a19e84d58c0fa7d644f41b53dc58d0d9fdf58f48b95383a71901a177` |
| `run_case.py` | `e14aa83e153c8cb80309d8fe093a5424d34ba4940665a4e57432dc9afbcc0338` |
| `test_controller.py` | `d5d85297a748ad851fd723342eff71290d28c6825a44f99644f5dcb63bbcaaa6` |
| `test_overlay.py` | `a5aafe9f74ae152b959fc072d04982bbdd4fb690af81b27f2f47c55f9681f6ea` |
| `test_verifier.py` | `d9ace6e619ac45c8aeb36fb480add39385098583b5eb9fecb1404a0ff5ef38dd` |
| `verify_private.py` | `40d4556a3097b37ee1a393211c98464934722e2aed1490b1eca29c598de2a7e1` |
