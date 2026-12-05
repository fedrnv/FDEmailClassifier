# FDEC-277: private profiled candidate startup comparison

Published candidate `00a8ae0` and base `2c24550`; owner-authorized developer
policy 5.7 SHA-256 `b7c6929e7bbf540ec19cf23beeca24d47030c7654ba5501e019ce5938b137dd8`.
The FDEC-276 tested normal optimized Linux CPU extension SHA-256 was
`a6ec6dd9e6266cbe1eb0b0de129601d93715fc7cb39aa898630465df9a626521`.
Its source archive and 14 LF-normalized reviewed file identities were verified
against the published code, and every worker rejected synthetic native exports.
The experiment reused the protected FDEC-272 synthetic manifests and test-only
signatures, the exact FDEC-267 private source and quantized files, and their
hard-linked caches. The test-only authority is not a real-use grant.

All 42 cases completed: three formats, seven nonempty role subsets and two
retention modes. In each pair the only profile difference was whether candidate
preparation retained every model snapshot or only the model roles selected for
native startup; both modes checked every file and retained the small metadata.
No inference, actual mail, network sockets, model output, model distribution,
production guard change, pruning, deployment or FDFiles integration occurred.

Each separate systemd unit used shared sealed Linux snapshots, 2,048 context
tokens, two configured CPU threads, queue capacity one, 9 GiB cgroup memory
maximum, zero swap, private networking, socket-family restrictions, two CPU
quota, 128 tasks and no inherited socket. Workers independently checked memory
and swap caps and denied IPv4, IPv6 and Unix sockets. CPU quota and task limits
were configured, not independently sampled in each worker. The host had roughly
14 GiB available before the series. Models and hashes remain on the authorized
VPS. MiB means 1,048,576 bytes; each figure is one warm-cache observation. RSS
and cgroup attribution differ, including shared pages and page-cache accounting;
these are startup measurements, not full-service memory requirements or
statistical latency estimates.

| Format | Roles | Snapshot full / selected, MiB | Cgroup peak full / selected, MiB | RSS peak full / selected, MiB | Candidate full / selected, s | Startup full / selected, s |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| F16 | 833+1234+encoder | 3724.8 / 3724.8 | 4570.0 / 4569.9 | 4549.1 / 4549.0 | 3.970 / 3.961 | 3.208 / 3.289 |
| F16 | 833 | 3724.8 / 1142.7 | 4017.3 / 1429.5 | 1436.4 / 1436.4 | 3.912 / 2.705 | 1.029 / 1.054 |
| F16 | 1234 | 3724.8 / 1142.7 | 4017.3 / 1429.3 | 1436.5 / 1436.3 | 3.911 / 2.709 | 1.000 / 1.084 |
| F16 | encoder | 3724.8 / 1439.4 | 4017.8 / 1727.0 | 1733.2 / 1733.3 | 3.900 / 2.830 | 1.212 / 1.245 |
| F16 | 833+1234 | 3724.8 / 2285.4 | 4293.0 / 2849.8 | 2846.1 / 2846.1 | 4.001 / 3.287 | 2.124 / 2.059 |
| F16 | 833+encoder | 3724.8 / 2582.1 | 4293.1 / 3148.0 | 3142.7 / 3142.8 | 3.897 / 3.398 | 2.249 / 2.219 |
| F16 | 1234+encoder | 3724.8 / 2582.1 | 4293.5 / 3148.1 | 3142.8 / 3142.7 | 3.919 / 3.391 | 2.216 / 2.230 |
| Q8 | 833+1234+encoder | 1987.1 / 1987.1 | 2820.3 / 2820.3 | 2811.3 / 2811.5 | 2.072 / 2.084 | 2.059 / 2.141 |
| Q8 | 833 | 1987.1 / 609.8 | 2275.1 / 894.0 | 903.6 / 903.7 | 2.065 / 1.458 | 0.667 / 0.662 |
| Q8 | 1234 | 1987.1 / 609.8 | 2274.8 / 894.3 | 903.7 / 903.4 | 2.071 / 1.455 | 0.631 / 0.662 |
| Q8 | encoder | 1987.1 / 767.5 | 2275.4 / 1052.5 | 1061.1 / 1061.1 | 2.080 / 1.528 | 0.730 / 0.751 |
| Q8 | 833+1234 | 1987.1 / 1219.7 | 2549.0 / 1780.0 | 1780.4 / 1780.5 | 2.059 / 1.753 | 1.321 / 1.279 |
| Q8 | 833+encoder | 1987.1 / 1377.3 | 2549.3 / 1938.3 | 1938.2 / 1938.0 | 2.074 / 1.846 | 1.481 / 1.478 |
| Q8 | 1234+encoder | 1987.1 / 1377.3 | 2549.3 / 1938.3 | 1938.0 / 1937.9 | 2.085 / 1.826 | 1.366 / 1.380 |
| Q4 | 833+1234+encoder | 1218.5 / 1218.5 | 2048.5 / 2052.0 | 2042.6 / 2042.7 | 1.279 / 1.284 | 1.466 / 1.535 |
| Q4 | 833 | 1218.5 / 378.3 | 1503.8 / 661.8 | 672.2 / 672.1 | 1.261 / 0.888 | 0.488 / 0.524 |
| Q4 | 1234 | 1218.5 / 378.3 | 1503.5 / 661.5 | 672.3 / 672.2 | 1.386 / 0.907 | 0.499 / 0.521 |
| Q4 | encoder | 1218.5 / 461.8 | 1504.1 / 745.6 | 755.3 / 755.6 | 1.266 / 0.913 | 0.553 / 0.531 |
| Q4 | 833+1234 | 1218.5 / 756.7 | 1777.8 / 1315.3 | 1317.4 / 1317.5 | 1.266 / 1.073 | 1.008 / 0.957 |
| Q4 | 833+encoder | 1218.5 / 840.1 | 1778.3 / 1398.8 | 1400.8 / 1400.8 | 1.278 / 1.109 | 1.086 / 1.009 |
| Q4 | 1234+encoder | 1218.5 / 840.1 | 1777.8 / 1398.8 | 1400.9 / 1400.8 | 1.282 / 1.116 | 0.999 / 1.016 |

Candidate time includes verification of all files, sealing and hashing retained
snapshots. Startup time ends when the runtime returns; it excludes classification.
For one 833 provider, full versus selected cgroup peak fell from 4,017.3 to
1,429.5 MiB (F16), 2,275.1 to 894.0 MiB (Q8), and 1,503.8 to 661.8 MiB
(Q4). Three-role measurements retain all three files, so they show no comparable
snapshot saving. Quantized sizes and startup memory do not establish quality,
security-head equivalence, real-mail authority or service sizing. Q4 previously
changed phishing outcomes in a synthetic comparison; these new startup results
do not resolve that concern.

## Verification

- AC-01: scoped assessment and separate agent review in the same workspace;
  verified the nine protected inputs and fixture hard links before and after,
  checked the source/archive/native identities, and completed both technical
  modes with artificial GGUF files and synthetic authority. This is an
  engineering review, not independent legal advice or model admission.
- AC-02: `run_cases.py --measure` completed all 42 isolated units with zero
  memory-max, OOM or OOM-kill events. No worker invoked classification.
- AC-03: `aggregate_results.py` separately matched all worker files against the
  controller records, roles, test scope, timing, budget and memory events;
  computed expected budgets from the synthetic manifest, including both
  runtime-contract snapshot slots; and emitted the table above. Input identity
  verification was repeated after the run. The protected controller SHA-256 is
  `264e5619898963d6ac1fc1ca31ed8a54796978024a2b723deb82f7f94577201c` and
  the aggregate SHA-256 is
  `be5cd69623d430f4c7c01ce8a39357ad863fee30eecc88e8267ad9b45a5ccf3f`.

The first technical preflight stopped before opening model files because a
harness replacement gave the synthetic cache an incorrect path. It was retained
in a separate private directory; the path was corrected and both technical
modes passed in a new workspace. The first aggregate check correctly stopped
because its expected budget omitted the second runtime-contract slot; the
aggregator was corrected against the source binding and revalidated all existing
records without rerunning the measurements. The earlier failed verification
invocation used a Python environment without `cryptography`; the existing
system Python with that dependency passed. None of these failures altered the
protected inputs. Detailed records and earlier technical outputs remain private.

## LF-normalized harness identities

- `aggregate_results.py`: `c08dc3bee7107315b77efc3647fc2d7d3b0704648a535f9b89f44c959bc4be25`
- `run_cases.py`: `09750b8bb397dd905a8062fe8c5c4a321ef9997655fb38afde1e5f7d6fe59e73`
- `source-identities.json`: `8278db48af37e5b398e0314162de3f42bc1ff1d8640ca8e359051f79616e08e0`
- `startup_case.py`: `dcb74d0962a9d9fc57f5fff2c9c2bdf0567a39e73fb8c361429a1c032e81b627`
- `verify_inputs.py`: `7a29b13fdb6dbbf21e83f421e07c0b7f3154e49aa41be6646a8d8f780656b55b`
- `verify_source.py`: `1e1f14e8043e2f7d1376a0fb484012b635fda8968c14570dc76507a6fd0464e9`
