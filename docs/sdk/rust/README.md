# Rust SDK v1

Use `fdemailclassifier_core::sdk_v1` for the versioned in-process API. No HTTP
service, Python installation or asynchronous framework is required. The source
crate is not yet a published package. Production model admission remains gated.

`Classifier::start` consumes an independently admitted selected bundle, model
configuration, runtime limits, role profile and classification settings.
`Classifier::from_runtime` instead consumes an existing host-controlled selected
runtime, retaining its protected snapshots, status guards and resource ownership.
Neither constructor grants rights to a model or creates admission from a path.
The host must verify current model authority and authorization for each input
before submitting it, and recheck authority before publishing any result.

```compile_fail
use fdemailclassifier_core::sdk_v1::{Classifier, Settings};

let settings = Settings::new(1).unwrap();
let _ = Classifier::from_runtime(std::path::Path::new("model.gguf"), settings);
```

```no_run
use fdemailclassifier_core::sdk_v1::{
    Classifier, PreparedEmail, Classification, Error,
};

fn synchronous(client: &Classifier, email: PreparedEmail)
    -> Result<Classification, Error>
{
    client.classify(email)
}

async fn asynchronous(client: &Classifier, email: PreparedEmail)
    -> Result<Classification, Error>
{
    client.submit(email)?.await
}
```

Prepare bounded plain/HTML fields with `from_fields`, or MIME with `from_mime`.
`EmailLimits` controls normalization; truncated or oversized prepared input is
rejected by the worker. Errors have static messages without email content.
`Settings::new` accepts 1–3 attempts. `Limits::new` accepts a queue of 1–32 and
request/startup timeouts greater than zero and at most 300 seconds. A role profile
must be nonempty; omitted roles retain the worker's existing unknown semantics.

`submit` returns a single-use `ClassificationRequest`. Call `wait` synchronously,
or `.await` it. `into_async`/`classify_async` return a `ClassificationFuture` and
report waiter allocation failure immediately. Poll never runs inference or waits
for a model response. This adapter uses at most 32 helper waiter threads across
the process, separate from the existing inference queue/session/thread budget.
Waiter exhaustion returns `ResourceLimit` and cancels the submitted request.
A full inference queue returns `Busy` before accepting the input. Worker
deadlines still apply. Keep the classifier alive until requests finish.
Dropping it shuts down its worker.

Requests and futures cancel on drop. A `cancellation()` handle can cancel from
another thread. Cancellation is cooperative; once the worker's wait has completed,
it does not retract the buffered result, even before the next Future poll.
Completed futures must not be polled again. No message content is logged.

`Classification` is advisory v1 metadata, including topics and independently
assessed security fields. It performs no mailbox action. FDFiles persistence must
use the host-controlled request receipt and current status/rights transaction
checks. `wait_bound` retains execution/input binding; unbound synthetic requests
fail closed. The lower-level selected runtime remains available when the host
needs receipt issuance and rechecks before category publication.

Run the input/configuration example with:

```text
cargo run --locked -p fdemailclassifier-example
```

It uses a synthetic message and performs no inference. Direct SDK contract tests:

```text
cargo test --locked -p fdemailclassifier-core --features synthetic-fixtures sdk_v1 -- --test-threads=1
```

The opt-in fixture feature has fixed synthetic inputs and is absent by default;
it never admits a trained model or qualifies real-mail processing.
