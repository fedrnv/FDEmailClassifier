// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
//! Local-first email classification core.
//!
//! Versioned advisory classification contract and an optional local CPU backend.
//! Model-package admission and the classification engine remain separate work.

pub mod classifier;
pub mod email;
pub mod inference;
pub mod models;
pub mod runtime;
pub mod schema;

/// Versioned in-process Rust SDK for the selected multi-model classifier.
///
/// Construction requires an independently admitted bundle or an existing
/// host-controlled runtime. This API never grants model or mailbox authority.
#[doc = include_str!("../../../docs/sdk/rust/README.md")]
pub mod sdk_v1 {
    pub use crate::classifier::Settings;
    pub use crate::email::{
        BodyFormat, EmailError, Limits as EmailLimits, PreparedEmail, from_fields, from_mime,
    };
    pub use crate::inference::Configuration as ModelConfiguration;
    pub use crate::runtime::selected::{
        AdmittedSelectedBundle, BoundClassification, SelectedCancellationHandle as Cancellation,
        SelectedModelProfile as ModelProfile,
    };
    use crate::runtime::selected::{SelectedRequest, SelectedRuntime};
    pub use crate::runtime::{Limits, RuntimeError as Error};
    pub use crate::schema::Classification;
    use std::future::{Future, IntoFuture};
    use std::pin::Pin;
    use std::sync::atomic::{AtomicUsize, Ordering};
    use std::sync::{Arc, Mutex};
    use std::task::{Context, Poll, Waker};

    /// Owns the bounded worker. Dropping it cancels active work and closes its queue.
    pub struct Classifier {
        runtime: SelectedRuntime,
        settings: Settings,
    }

    impl Classifier {
        pub fn start(
            bundle: AdmittedSelectedBundle,
            model: ModelConfiguration,
            limits: Limits,
            profile: ModelProfile,
            settings: Settings,
        ) -> Result<Self, Error> {
            SelectedRuntime::start_with_profile(bundle, model, limits, profile)
                .map(|runtime| Self::from_runtime(runtime, settings))
        }

        /// Preserve the admission and retained-resource ownership of an existing runtime.
        ///
        /// The host still checks current model authority and input authorization before
        /// submission, and rechecks authority before publishing a result.
        pub fn from_runtime(runtime: SelectedRuntime, settings: Settings) -> Self {
            Self { runtime, settings }
        }

        /// Submit without waiting. A full worker queue returns `Error::Busy`.
        pub fn submit(&self, email: PreparedEmail) -> Result<ClassificationRequest, Error> {
            self.runtime
                .submit(email, self.settings)
                .map(ClassificationRequest::from)
        }

        pub fn classify(&self, email: PreparedEmail) -> Result<Classification, Error> {
            self.submit(email)?.wait()
        }

        /// The returned Future waits on a bounded helper thread, never the executor.
        /// Dropping the Future cancels the submitted request.
        pub fn classify_async(&self, email: PreparedEmail) -> Result<ClassificationFuture, Error> {
            self.submit(email)?.into_async()
        }
    }

    /// A single-use request. Drop cancels work; an already returned result cannot be retracted.
    pub struct ClassificationRequest(SelectedRequest);

    impl From<SelectedRequest> for ClassificationRequest {
        fn from(request: SelectedRequest) -> Self {
            Self(request)
        }
    }

    impl ClassificationRequest {
        pub fn cancellation(&self) -> Cancellation {
            self.0.cancellation_handle()
        }
        pub fn cancel(&self) {
            self.0.cancel();
        }
        pub fn wait(self) -> Result<Classification, Error> {
            self.0.wait_classification()
        }

        /// Keep execution/input identities for the host's separate persistence checks.
        /// Advisory output alone is insufficient to authorize category publication.
        pub fn wait_bound(self) -> Result<BoundClassification, Error> {
            self.0.wait_bound_classification()
        }

        /// At most 32 SDK waiter threads may be alive process-wide. Exhaustion
        /// returns `ResourceLimit` and cancels this request without spawning.
        pub fn into_async(self) -> Result<ClassificationFuture, Error> {
            let permit = WaiterPermit::acquire(&WAITERS)?;
            let cancellation = self.cancellation();
            let state = Arc::new(Mutex::new(Completion::default()));
            let worker_state = Arc::clone(&state);
            std::thread::Builder::new()
                .name("fdec-sdk-wait".into())
                .spawn(move || {
                    let _permit = permit;
                    let result =
                        std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| self.wait()))
                            .unwrap_or(Err(Error::Unavailable));
                    let wake = {
                        let mut state = worker_state.lock().unwrap_or_else(|e| e.into_inner());
                        state.result = Some(result);
                        state.waker.take()
                    };
                    if let Some(waker) = wake {
                        waker.wake();
                    }
                })
                .map_err(|_| Error::Unavailable)?;
            Ok(ClassificationFuture {
                state,
                cancellation,
            })
        }
    }

    impl IntoFuture for ClassificationRequest {
        type Output = Result<Classification, Error>;
        type IntoFuture = RequestFuture;
        fn into_future(self) -> RequestFuture {
            RequestFuture(self.into_async())
        }
    }

    /// Future returned by `request.await`; waiter-allocation errors become its result.
    pub struct RequestFuture(Result<ClassificationFuture, Error>);
    impl Future for RequestFuture {
        type Output = Result<Classification, Error>;
        fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output> {
            match &mut self.get_mut().0 {
                Ok(future) => Pin::new(future).poll(cx),
                Err(error) => Poll::Ready(Err(*error)),
            }
        }
    }

    const MAX_WAITERS: usize = 32;
    static WAITERS: AtomicUsize = AtomicUsize::new(0);
    struct WaiterPermit<'a>(&'a AtomicUsize);
    impl<'a> WaiterPermit<'a> {
        fn acquire(counter: &'a AtomicUsize) -> Result<Self, Error> {
            counter
                .fetch_update(Ordering::AcqRel, Ordering::Acquire, |count| {
                    (count < MAX_WAITERS).then_some(count + 1)
                })
                .map(|_| Self(counter))
                .map_err(|_| Error::ResourceLimit)
        }
    }
    impl Drop for WaiterPermit<'_> {
        fn drop(&mut self) {
            self.0.fetch_sub(1, Ordering::AcqRel);
        }
    }

    #[derive(Default)]
    struct Completion {
        result: Option<Result<Classification, Error>>,
        waker: Option<Waker>,
    }

    /// Executor-independent Future with cancellation on drop. Poll performs no
    /// inference or blocking receive. Results remain advisory, including security labels.
    pub struct ClassificationFuture {
        state: Arc<Mutex<Completion>>,
        cancellation: Cancellation,
    }
    impl ClassificationFuture {
        pub fn cancellation(&self) -> Cancellation {
            self.cancellation.clone()
        }
        pub fn cancel(&self) {
            self.cancellation.cancel();
        }
    }
    impl Future for ClassificationFuture {
        type Output = Result<Classification, Error>;
        fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output> {
            let mut state = self.state.lock().unwrap_or_else(|e| e.into_inner());
            match state.result.take() {
                Some(result) => Poll::Ready(result),
                None => {
                    state.waker = Some(cx.waker().clone());
                    Poll::Pending
                }
            }
        }
    }
    impl Drop for ClassificationFuture {
        fn drop(&mut self) {
            self.cancellation.cancel();
        }
    }

    #[cfg(all(test, feature = "synthetic-fixtures"))]
    mod tests {
        use super::*;
        use crate::runtime::selected::synthetic;
        use std::sync::mpsc;
        use std::task::Wake;
        use std::time::{Duration, Instant};

        struct Signal(mpsc::Sender<()>);
        impl Wake for Signal {
            fn wake(self: Arc<Self>) {
                let _ = self.0.send(());
            }
        }
        fn finish(
            mut future: impl Future<Output = Result<Classification, Error>> + Unpin,
        ) -> Result<Classification, Error> {
            let (send, receive) = mpsc::channel();
            let waker = Waker::from(Arc::new(Signal(send)));
            let mut cx = Context::from_waker(&waker);
            let deadline = Instant::now() + Duration::from_secs(5);
            loop {
                if let Poll::Ready(result) = Pin::new(&mut future).poll(&mut cx) {
                    return result;
                }
                receive
                    .recv_timeout(deadline.saturating_duration_since(Instant::now()))
                    .unwrap();
            }
        }

        #[test]
        fn sync_and_await_return_equal_typed_results() {
            let session = synthetic::session(false).unwrap();
            let sync =
                ClassificationRequest::from(session.submit(Settings::new(1).unwrap()).unwrap())
                    .wait()
                    .unwrap();
            let request =
                ClassificationRequest::from(session.submit(Settings::new(1).unwrap()).unwrap());
            let asynchronous = finish(request.into_future()).unwrap();
            assert_eq!(sync, asynchronous);
        }

        #[test]
        fn full_queue_reports_busy_and_future_cancellation_wakes_executor() {
            let session = synthetic::session(true).unwrap();
            let started = session.started_handle();
            let settings = Settings::new(1).unwrap();
            let request = ClassificationRequest::from(session.submit(settings).unwrap());
            let mut future = request.into_async().unwrap();
            let (send, receive) = mpsc::channel();
            let waker = Waker::from(Arc::new(Signal(send)));
            assert!(
                Pin::new(&mut future)
                    .poll(&mut Context::from_waker(&waker))
                    .is_pending()
            );
            let deadline = Instant::now() + Duration::from_secs(2);
            while !started.started() {
                assert!(Instant::now() < deadline);
                std::thread::sleep(Duration::from_millis(1));
            }

            let queued = ClassificationRequest::from(session.submit(settings).unwrap());
            assert!(matches!(session.submit(settings), Err(Error::Busy)));
            queued.cancel();
            future.cancel();
            receive.recv_timeout(Duration::from_secs(2)).unwrap();
            assert_eq!(finish(future), Err(Error::Cancelled));
            assert_eq!(queued.wait(), Err(Error::Cancelled));
        }

        #[test]
        fn drop_cancels_worker_and_waiter_releases_capacity() {
            let session = synthetic::session(true).unwrap();
            let started = session.started_handle();
            let request =
                ClassificationRequest::from(session.submit(Settings::new(1).unwrap()).unwrap());
            let future = request.into_async().unwrap();
            let completion = Arc::clone(&future.state);
            let deadline = Instant::now() + Duration::from_secs(2);
            while !started.started() {
                assert!(Instant::now() < deadline);
                std::thread::sleep(Duration::from_millis(1));
            }
            drop(future);
            // Observe cancellation at the waiter; do not cancel through another handle.
            loop {
                if let Some(result) = completion.lock().unwrap().result.take() {
                    assert_eq!(result, Err(Error::Cancelled));
                    break;
                }
                assert!(Instant::now() < deadline);
                std::thread::sleep(Duration::from_millis(1));
            }
            let counter = AtomicUsize::new(MAX_WAITERS);
            assert!(matches!(
                WaiterPermit::acquire(&counter),
                Err(Error::ResourceLimit)
            ));
            counter.store(0, Ordering::Release);
            drop(WaiterPermit::acquire(&counter).unwrap());
            assert_eq!(counter.load(Ordering::Acquire), 0);
        }

        #[test]
        fn invalid_configuration_and_unbound_publication_fail_closed() {
            assert!(Settings::new(0).is_err());
            assert!(matches!(
                Limits::new(0, Duration::from_secs(1), Duration::from_secs(1)),
                Err(Error::InvalidLimits)
            ));
            assert!(matches!(
                ModelProfile::new(false, false, false),
                Err(Error::InvalidLimits)
            ));
            let session = synthetic::session(false).unwrap();
            let request =
                ClassificationRequest::from(session.submit(Settings::new(1).unwrap()).unwrap());
            assert!(matches!(request.wait_bound(), Err(Error::Unavailable)));
        }
    }
}
