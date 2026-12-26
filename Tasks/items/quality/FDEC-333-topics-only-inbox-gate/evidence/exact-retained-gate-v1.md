# FDEC-333 exact retained Inbox gate

Both criteria passed on the isolated Windows CPU receiver with invented
email, the two-payload retained 833 package, and the managed FDFiles v4 route.
The gate observed four threads reaching the original SDK startup method.
The native extension matched the locked offline build retained at the earlier
checkpoint.

FDEmailClassifier execution and verification base fa81c2878c73a996c99632e722eadf9867fb3156, tree 8b78a9b548ec5eae21f4b8f3cf2d4dfd17fc6aaa.
FDFiles execution pinned e3dc63fa495a77fc7591276f6754f520b81d126d, tree 76923bf277ed0bf1af448692ee249c6e6d26fb9e. The export independently
verified 1,849 Git blobs including source, fixture helpers and rule files.
The FDS-2361 candidate 43a1bb9a7a19e999419af75f98e243a3e576a5f1 was independently Accepted and its Done
event EVT-ecb97baf-7208-4088-ab33-6891a0cb812b was read back at 6f87c7fc420603195279e87c3ce9b88f7444b997.

The complete FDFiles src tree 3bd8a34b061897ab5502ff5c89a0fa381870f3ed is identical at all three revisions.
The sole scoped difference is the synthetic observer in
tests/test_fdec_reduced_topics_integration.py. The retained driver uses
tests/test_fdec_mail_results.py and the unchanged managed source. The verified
runs were reused after producer closure under the same functional source,
SDK, fixture, authority and tools. The [producer closure](https://github.com/fedrnv/FDFiles/blob/6f87c7fc420603195279e87c3ce9b88f7444b997/Tasks/items/email/fds-2361-reduced-topics-cpu-threads/evidence/20261226T224804Z-closure.json)
and [exact gate receipt](exact-retained-gate-v1.json) identify the exact inputs.

| Check | Result |
| --- | --- |
| AC-01 admission and classification | The protected v4 route loaded the exact topic-only model and saved a valid v1 classification with work and finance, unknown priority and security and review as the suggestion. Paired provenance matched the current scoped grant, the category read found the result, and the ordinary Inbox row was unchanged. |
| AC-02 request and revision fences | Changing the prepared subject after the real receipt was rejected by the original SDK bind. Updating the message after submission produced stale and repeat completion produced consumed. Both messages remained in ordinary Inbox and unclassified, with zero paired result rows. |
| AC-02 authority fence | After a real native receipt arrived, the isolated clock crossed expiry immediately before the original final verifier. Publication failed and prior classification category access failed closed. Ordinary Inbox still listed the messages. |
| AC-02 expired startup or absent model | A simulated expired status denied managed startup. In a fresh managed process the exact current authority reached the original SDK prepare call with the prompt and no model, which rejected candidate verification. Both cases preserved ordinary Inbox and saved neither classifier result nor authority row. |

With a 3 GiB snapshot budget, 300-second request deadline and 360-second
queue lease, start and submission took 33.107 seconds. The positive native
wait took 292.708 seconds. Category read completed 326.099 seconds after
managed startup began. The three negative native waits were 259.830,
233.134 and 215.819 seconds. These are diagnostic local observations.

The protected fds2264-local-v1 transfer independently pinned the issuer,
installation, signed status, revision floor, model and prompt. The current
status expires 2026-12-28T14:50:55Z. The exact payload and authority-binding
digests are recorded in the bounded receipt.

CPython 3.13.17 invoked python -B exact_gate_four_threads.py with the
protected handoff, independent trust root and local result root, then ran
python -B missing_model_four_threads.py with the same handoff and independent
trust root in a fresh process. PYTHONPATH bound the isolated SDK and FDFiles
source export. Both processes exited 0. Observer wrappers forwarded the
original managed start, native wait, result bind and verifier. The expiry
scenario changed only the isolated test clock. Temporary mailbox databases,
configurations, the prompt cache copy and the duplicate source archive were
removed. Protected staging is empty. The frozen source, SDK and hash-bound
local evidence remain available for the independent FDEC-334 review.
