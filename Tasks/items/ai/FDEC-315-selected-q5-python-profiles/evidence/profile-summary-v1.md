# FDEC-315 selected Q5 Python profiles: aggregate

Seven sequential, isolated CPU cases used the same 24 invented short inputs,
two CPU threads, adaptive 1280-to-2048 context and the selected Q5 shared base.
Each completed all 24 selected-role paths without a recorded guard denial,
`SafeFallback` or retry. Each case and its comparison were separately recounted
by a read-only reviewer; the model was not rerun by that reviewer.

| Mask | Selected roles | Median seconds | Maximum observed process RSS, KiB | Full structured matches against mask 7 |
| --- | --- | ---: | ---: | ---: |
| 1 | First general | 4.331 | 819,484 | 15/24 |
| 2 | Second general | 4.334 | 819,616 | 9/24 |
| 3 | Both general | 8.597 | 1,017,548 | 16/24 |
| 4 | Security | 0.179 | 812,236 | 0/24 |
| 5 | First general and security | 4.519 | 1,008,896 | 20/24 |
| 6 | Second general and security | 4.349 | 1,009,316 | 16/24 |
| 7 | Both general and security | 8.696 | 1,205,088 | Baseline |

Each RSS figure is the largest Linux `ru_maxrss` snapshot recorded for the
Python process during requests, including native threads. It is not a request
allocation or a complete service/cgroup peak; later verification may have a
higher process peak. Observed full-cgroup peaks were approximately 2.63–2.75
GiB and include retained-input verification and filesystem cache. They do not
establish a production memory requirement. Separate cases have different cache
and host conditions; their medians are observations, not a controlled
throughput benchmark.

The security-enabled partial profiles matched all three full-profile security
wire fields on all 24 pairs. For spam and phishing, each security-enabled
profile reported eight `clear` and 16 `unknown` values, with no `flagged`
values. Malware is unsupported and remained `unknown` throughout. Profiles
without the security role report `unknown`; equality of those wire values is
not an equivalent security assessment. All non-security fields matched the
full profile in mask 3, 20/24 pairs in mask 5 and 16/24 pairs in mask 6.
These are output comparisons on a small unlabeled synthetic set: they do not
prove which configuration is more accurate or establish detection quality.

Profile 7 matched the retained FDEC-313 full-profile output on all 24 inputs.
Its older bootstrap did not produce a nonce-bound process receipt; provenance
of its retained files relies on the trusted root VPS and saved host evidence.
The six partial cases have nonce-bound process gates and receipts. See the
individual `profile*-result-v1.md` notes for exact observations and limits.
There is no grant for real mail, external distribution, deployment or release.
