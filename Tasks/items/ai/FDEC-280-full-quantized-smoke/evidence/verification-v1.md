# FDEC-280 full-classifier synthetic comparison

The private comparison exercised the complete three-role classifier with the
original authenticated prompt, spam and phishing heads and calibrations, and
the original F16 or exact FDEC-267 Q8_0 and Q4_K_M weights. It used the guarded
FDEC-279 Python runtime, synthetic manifests and a test-only issuer, not a
production use grant. The 24 inputs were newly invented: eight intended
phishing, eight intended spam and eight ordinary. These are author-intended
groups, not independently validated labels. Inputs, individual outputs, model
identities and weights remain protected on the owner-authorized VPS.

All three isolated CPU cases returned 24 strict-schema results with no recorded
request errors, OOM, OOM-kill or cgroup memory-limit events. Both original and
derivative inputs and the private runtime were verified before and after the
matrix. The [interrupted initial F16 case](interrupted-v2.md) and the failed
preflight are retained and reported separately; the initial F16 results are
not counted in the table or as independent examples.

| Format | Weight total, GiB | Full-case cgroup peak, MiB | Median request, seconds | Valid results |
| --- | ---: | ---: | ---: | ---: |
| F16 | 3.64 | 4698.5 | 9.793 | 24/24 |
| Q8_0 | 1.94 | 2958.0 | 9.422 | 24/24 |
| Q4_K_M | 1.19 | 2195.3 | 7.309 | 24/24 |

The weight totals come from FDEC-267; the cgroup peaks include the bounded test
process and charged pages, not an entire service. Compared with F16, the
observed peaks were 37.04% lower for Q8 and 53.28% lower for Q4. These are
single-host, warmed-input observations with two CPU threads, queue capacity
one, a 2,048-token context and no swap. They are not sizing guarantees,
throughput benchmarks, cold-start measurements or production capacity claims.

## Security decisions and matched results

For all three formats the phishing head returned `unknown` on all eight
intended phishing examples, and the spam head returned `unknown` on all eight
intended spam examples. On those 16 examples both heads returned `unknown`;
no positive result was produced. On the eight ordinary examples, phishing was
`clear` for all formats; spam was `clear` for seven and `unknown` for one in
F16 and Q4, and `clear` for all eight in Q8. Malware was `unknown` for all 24
examples in all three formats. No decision correctness or protective capability
is established by these small synthetic groups.

| Candidate vs F16 | Complete result equal | Topic set equal | Priority equal | Action equal | Status equal |
| --- | ---: | ---: | ---: | ---: | ---: |
| Q8_0 | 23/24 | 24/24 | 24/24 | 24/24 | 24/24 |
| Q4_K_M | 21/24 | 22/24 | 24/24 | 23/24 | 24/24 |

For Q8, one ordinary example changed its spam decision from `unknown` to
`clear`; all other spam decisions and all phishing and malware decisions
matched F16. All three security heads matched F16 for all Q4 cases in this
corpus. No `flagged` decision occurred in any format. This does not erase the
separate FDEC-273 observation that Q4 changed two phishing abstentions to
`clear` on a different unlabeled corpus, or the prior FDEC-087 observation of
abstention on all 11 positive security cases. The full runtime does not expose
which general route or fallback was used, so no route claim is made.

## Verification

| AC | Evidence and result |
| --- | --- |
| AC-01 | [Scoped assessment](private-full-comparison-assessment-v1.md) and separate technical review; before/after verification of original and derivative model identities, original metadata and heads, private runtime, test issuer and bound corpus; three isolated preflights. PASS for the limited synthetic operation. |
| AC-02 | Sequential `run_cases.py` launched one private systemd unit per format with 9 GiB cgroup memory limit, zero swap, two CPUs, 128 tasks, private networking, restricted address families and a 3,600-second limit. Each worker checked live isolation and bound inputs. All 72 requests returned valid schemas; no case failed. |
| AC-03 | `verify_inputs.py --after` repeated input checks; `aggregate.py` validated protected before/after attestations, strict schemas, cases and controller records; `independent_recount.py` independently recomputed group counts, all paired security transitions and general-result comparisons. PASS. |

`test_controller.py` checked failed requests, partial cases, OOM, absent memory
metrics and protected output handling. `test_aggregate.py` checked paired
counts, error and unrun accounting, and rejection of malformed observations.
Each ran with isolated Python and bytecode disabled. The independent reviewer
is a separate agent session sharing the same workspace and VPS, not an external
organization. It identified and verified fixes for protected imports, memory
and error accounting, result/controller reconciliation and ambiguous starts.
The individual private records remain retained; only aggregate information is
published here. No actual or historical email, CUDA, pruning, production guard
change, deployment, release or distribution was involved. The unresolved
positive-security behavior and real-mail authority remain open.
