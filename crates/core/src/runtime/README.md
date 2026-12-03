# Concurrent inference session

Each session loads and owns its model on one worker thread. Submission is
nonblocking, the queue holds at most 32 bounded messages, and requests have
bounded deadlines. A process-wide reservation limits sessions, configured CPU
threads and requested GPU sessions; a GPU request reserves a GPU slot even if
the backend falls back to CPU. The model's reported effective device is exposed.
Caller cancellation, request drop and session drop signal active work and do
not publish late results. Reservations remain held until the worker actually
exits, including after a startup timeout.

Cancellation is cooperative. Native CPU decoding uses llama.cpp's abort
callback. The pinned upstream documents that callback as CPU-only; on Vulkan,
the adapter also checks between decoding steps, but a GPU operation already in
progress is not guaranteed to stop promptly. Request waiters still return when
cancelled or expired, and the worker retains its reservation until it stops.
Tokenization, model loading and individual GPU calls are not hard-preemptible.
Arbitrary model implementations must explicitly support controlled generation;
the default fails closed. No trained-model admission, accuracy claim, CUDA
support, real-mail use or authorization to perform mailbox actions is implied.

The selected route has a separate bounded session owning two general providers
and one base security encoder on a single worker. It reserves three CPU session
slots and their configured thread budgets, serializes each complete request and
can return either intermediate values or an advisory v1 classification. Any
incomplete general output, failed security computation, cancellation or deadline
prevents that result. Security
bands may themselves abstain. The selected bundle has no public constructor:
future admission must bind every model, prompt, specialist, calibration,
language and authorization to the evaluated package. Synthetic tests do not
qualify trained-model numerical parity, throughput or current rights.
The classification path preserves cancellation and the request deadline through
composition and never performs a suggested action.

For the 1.0 candidate, both selected general providers must produce valid,
classified results. If either is unavailable, returns malformed output, or
returns unknown or abstained, the request fails and publishes no category. A
later request can still run. The evaluated package permits a fallback, but its
original implementation is unavailable; this conservative choice is not claimed
to reproduce it. Previous evaluation metrics therefore do not by themselves
qualify this changed failure behavior or admit the trained model.
