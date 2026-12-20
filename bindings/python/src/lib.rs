// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
//! Local Python adapter. Model admission remains owned by the core.

mod bound;
mod candidate;
mod profile;
#[cfg(all(
    target_os = "linux",
    target_pointer_width = "64",
    feature = "native-cpu-shared-lora"
))]
mod quantized;
#[cfg(all(
    target_os = "linux",
    target_pointer_width = "64",
    feature = "native-cpu-shared-lora"
))]
mod quantized_clock;
#[cfg(any(target_os = "linux", windows))]
mod topics;

use fdemailclassifier_core::{
    classifier::Settings,
    email::{self, BodyFormat, Limits},
    inference::Configuration,
    models::{ModelDigest, selected::use_authority},
    runtime::{
        self,
        selected::{AdmittedSelectedBundle, SelectedRequest, SelectedRuntime},
    },
    schema::Classification,
};
use std::sync::Mutex;

use pyo3::{
    create_exception,
    exceptions::{PyRuntimeError, PyTimeoutError, PyValueError},
    prelude::*,
    types::{PyBytes, PyString},
};

create_exception!(_native, ModelUnavailableError, PyRuntimeError);
create_exception!(_native, InvalidInputError, PyValueError);
create_exception!(_native, ClassificationError, PyRuntimeError);
create_exception!(_native, NativeContextLimitError, ClassificationError);
create_exception!(_native, BusyError, PyRuntimeError);
create_exception!(_native, CancelledError, PyRuntimeError);
create_exception!(_native, StatusAuthenticationError, PyRuntimeError);
create_exception!(_native, StatusObservationError, PyRuntimeError);
const MAX_RESULT_BYTES: usize = 16 * 1024;

fn invalid() -> PyErr {
    InvalidInputError::new_err("invalid classifier input")
}
fn safe_text<'a>(value: &'a Bound<'_, PyAny>) -> PyResult<&'a str> {
    value
        .downcast::<PyString>()
        .map_err(|_| invalid())?
        .to_str()
        .map_err(|_| invalid())
}
fn safe_bytes<'a>(value: &'a Bound<'_, PyAny>) -> PyResult<&'a [u8]> {
    value
        .downcast::<PyBytes>()
        .map_err(|_| invalid())
        .map(|v| v.as_bytes())
}

/// Authenticated observations only; never a model admission or current pointer.
#[pyclass(name = "StatusObserver")]
struct PythonStatusObserver {
    issuer: [u8; 32],
    installation: ModelDigest,
    inner: Mutex<use_authority::StatusObserver>,
}

#[pymethods]
impl PythonStatusObserver {
    #[new]
    fn new(issuer: &Bound<'_, PyAny>, installation: &Bound<'_, PyAny>) -> PyResult<Self> {
        let issuer: [u8; 32] = safe_bytes(issuer)?.try_into().map_err(|_| invalid())?;
        let installation = ModelDigest::parse(safe_text(installation)?).map_err(|_| invalid())?;
        let inner =
            use_authority::StatusObserver::new(issuer, installation).map_err(|_| invalid())?;
        Ok(Self {
            issuer,
            installation,
            inner: Mutex::new(inner),
        })
    }

    fn observe(&self, status: &Bound<'_, PyAny>, signature: &Bound<'_, PyAny>) -> PyResult<()> {
        candidate::ensure_process()?;
        let status = safe_bytes(status)?;
        let signature: &[u8; 64] = safe_bytes(signature)?.try_into().map_err(|_| invalid())?;
        let authenticated =
            use_authority::authenticate_status(&self.issuer, self.installation, status, signature)
                .map_err(|_| StatusAuthenticationError::new_err("status authentication failed"))?;
        self.inner
            .lock()
            .map_err(|_| StatusObservationError::new_err("status observer unavailable"))?
            .observe(authenticated)
            .map_err(|_| StatusObservationError::new_err("status observation rejected"))
    }

    /// One consistent observation, possibly stale. None includes conflict.
    fn snapshot(&self, grant_id: &Bound<'_, PyAny>) -> PyResult<Option<(u64, String, bool)>> {
        candidate::ensure_process()?;
        let grant = ModelDigest::parse(safe_text(grant_id)?).map_err(|_| invalid())?;
        let guard = self
            .inner
            .lock()
            .map_err(|_| StatusObservationError::new_err("status observer unavailable"))?;
        Ok(guard.latest().map(|status| {
            (
                status.revision(),
                status.digest().to_hex(),
                status.revokes(grant),
            )
        }))
    }
}
fn unavailable() -> PyErr {
    ModelUnavailableError::new_err("no admitted model is available")
}
fn failed() -> PyErr {
    ClassificationError::new_err("classification failed")
}
fn runtime_error(error: runtime::RuntimeError) -> PyErr {
    match error {
        runtime::RuntimeError::InvalidLimits | runtime::RuntimeError::InputRejected => invalid(),
        runtime::RuntimeError::Busy | runtime::RuntimeError::ResourceLimit => {
            BusyError::new_err("classifier capacity unavailable")
        }
        runtime::RuntimeError::Unavailable => unavailable(),
        runtime::RuntimeError::Cancelled => CancelledError::new_err("classification cancelled"),
        runtime::RuntimeError::Timeout => {
            PyTimeoutError::new_err("classification deadline exceeded")
        }
        runtime::RuntimeError::ClassificationFailed => failed(),
    }
}

#[pyfunction]
fn validate_result(raw: &Bound<'_, PyAny>) -> PyResult<String> {
    let raw = safe_text(raw)?;
    if raw.len() > MAX_RESULT_BYTES {
        return Err(invalid());
    }
    let value: Classification = serde_json::from_str(raw).map_err(|_| invalid())?;
    serde_json::to_string(&value).map_err(|_| invalid())
}

#[pyfunction]
fn prepare_fields(
    subject: &Bound<'_, PyAny>,
    body: &Bound<'_, PyAny>,
    html: bool,
) -> PyResult<(String, String, bool, bool)> {
    let subject = safe_text(subject)?;
    let body = safe_text(body)?;
    let format = if html {
        BodyFormat::Html
    } else {
        BodyFormat::Plain
    };
    let item =
        email::from_fields(subject, body, format, Limits::default()).map_err(|_| invalid())?;
    Ok((
        item.subject().to_owned(),
        item.body().to_owned(),
        item.subject_truncated(),
        item.body_truncated(),
    ))
}

#[pyfunction]
fn prepare_mime(raw: &Bound<'_, PyAny>) -> PyResult<(String, String, bool, bool)> {
    let raw = raw.downcast::<PyBytes>().map_err(|_| invalid())?.as_bytes();
    let item = email::from_mime(raw, Limits::default()).map_err(|_| invalid())?;
    Ok((
        item.subject().to_owned(),
        item.body().to_owned(),
        item.subject_truncated(),
        item.body_truncated(),
    ))
}

// Keep the lock only while submitting. Dropping the selected runtime signals
// its active request and releases its queue; never wait while holding the lock.
fn with_open<T, R>(
    slot: &Mutex<Option<T>>,
    action: impl FnOnce(&T) -> Result<R, runtime::RuntimeError>,
) -> Result<R, runtime::RuntimeError> {
    let guard = slot
        .lock()
        .map_err(|_| runtime::RuntimeError::Unavailable)?;
    action(guard.as_ref().ok_or(runtime::RuntimeError::Unavailable)?)
}

fn close_slot<T>(slot: &Mutex<Option<T>>) {
    // Even a poisoned slot must release its session; never reuse poisoned state.
    let value = match slot.lock() {
        Ok(mut guard) => guard.take(),
        Err(poisoned) => poisoned.into_inner().take(),
    };
    drop(value); // shutdown must not run while the slot lock is held
}

type WaitForClassification =
    Box<dyn FnOnce() -> Result<Classification, runtime::RuntimeError> + Send>;

/// A single-use result with a cancellation signal independent of its waiter.
#[pyclass(name = "NativeRequest")]
pub struct NativeRequest {
    pid: u32,
    wait: Option<Mutex<Option<WaitForClassification>>>,
    cancel: Option<Box<dyn Fn() + Send + Sync>>,
}

impl NativeRequest {
    fn from_selected(request: SelectedRequest) -> Self {
        let cancellation = request.cancellation_handle();
        Self {
            pid: std::process::id(),
            wait: Some(Mutex::new(Some(Box::new(move || {
                request.wait_classification()
            })))),
            cancel: Some(Box::new(move || cancellation.cancel())),
        }
    }
}

impl Drop for NativeRequest {
    fn drop(&mut self) {
        if self.pid != std::process::id() {
            if let Some(value) = self.wait.take() {
                std::mem::forget(value);
            }
            if let Some(value) = self.cancel.take() {
                std::mem::forget(value);
            }
        }
    }
}

#[pymethods]
impl NativeRequest {
    fn result(&self, py: Python<'_>) -> PyResult<String> {
        candidate::ensure_process()?;
        let wait = self
            .wait
            .as_ref()
            .ok_or_else(failed)?
            .lock()
            .map_err(|_| failed())?
            .take()
            .ok_or_else(|| ClassificationError::new_err("request result already consumed"))?;
        let result = py.allow_threads(wait).map_err(runtime_error)?;
        serde_json::to_string(&result).map_err(|_| failed())
    }

    fn cancel(&self) -> PyResult<()> {
        candidate::ensure_process()?;
        (self.cancel.as_ref().ok_or_else(failed)?)();
        Ok(())
    }
}

/// A local session. The host owns trust, rights and current-status checks.
#[pyclass(name = "NativeClassifier")]
pub struct NativeClassifier {
    pid: u32,
    runtime: Option<NativeSession>,
}

impl Drop for NativeClassifier {
    fn drop(&mut self) {
        if self.pid != std::process::id()
            && let Some(value) = self.runtime.take()
        {
            std::mem::forget(value);
        }
    }
}

enum NativeSession {
    Admitted(Mutex<Option<SelectedRuntime>>),
    #[cfg(feature = "synthetic-fixtures")]
    Synthetic(
        Mutex<
            Option<fdemailclassifier_core::runtime::selected::synthetic::SyntheticSelectedSession>,
        >,
    ),
}

impl NativeClassifier {
    pub(crate) fn from_host_runtime(runtime: SelectedRuntime) -> PyResult<Self> {
        if !candidate::is_original_process() {
            std::mem::forget(runtime);
            return Err(unavailable());
        }
        Ok(Self {
            pid: std::process::id(),
            runtime: Some(NativeSession::Admitted(Mutex::new(Some(runtime)))),
        })
    }

    pub fn from_admitted(
        bundle: AdmittedSelectedBundle,
        config: Configuration,
        limits: runtime::Limits,
    ) -> Result<Self, runtime::RuntimeError> {
        if !candidate::is_original_process() {
            // A foreign-process bundle may hold inherited synchronization state.
            std::mem::forget(bundle);
            return Err(runtime::RuntimeError::Unavailable);
        }
        Ok(Self {
            pid: std::process::id(),
            runtime: Some(NativeSession::Admitted(Mutex::new(Some(
                SelectedRuntime::start(bundle, config, limits)?,
            )))),
        })
    }

    fn submit_selected(
        &self,
        subject: &Bound<'_, PyAny>,
        body: &Bound<'_, PyAny>,
        html: bool,
        attempts: u8,
    ) -> PyResult<SelectedRequest> {
        candidate::ensure_process()?;
        let subject = safe_text(subject)?;
        let body = safe_text(body)?;
        let request = match self.runtime.as_ref().ok_or_else(unavailable)? {
            NativeSession::Admitted(slot) => {
                let format = if html {
                    BodyFormat::Html
                } else {
                    BodyFormat::Plain
                };
                let item = email::from_fields(subject, body, format, Limits::default())
                    .map_err(|_| invalid())?;
                let settings = Settings::new(attempts).map_err(|_| invalid())?;
                with_open(slot, |runtime| runtime.submit(item, settings))
            }
            #[cfg(feature = "synthetic-fixtures")]
            NativeSession::Synthetic(slot) => {
                // Check raw input before normalization and never pass it to the
                // worker. The core fixture constructs the fixed message itself.
                if subject != "Synthetic subject" || body != "Synthetic body" || html {
                    return Err(invalid());
                }
                let settings = Settings::new(attempts).map_err(|_| invalid())?;
                with_open(slot, |session| session.submit(settings))
            }
        }
        .map_err(runtime_error)?;
        Ok(request)
    }
}

#[pymethods]
impl NativeClassifier {
    #[pyo3(signature = (subject, body, *, html=false, attempts=1))]
    fn submit(
        &self,
        subject: &Bound<'_, PyAny>,
        body: &Bound<'_, PyAny>,
        html: bool,
        attempts: u8,
    ) -> PyResult<NativeRequest> {
        Ok(NativeRequest::from_selected(
            self.submit_selected(subject, body, html, attempts)?,
        ))
    }

    #[pyo3(signature = (subject, body, *, html=false, attempts=1))]
    fn submit_bound(
        &self,
        subject: &Bound<'_, PyAny>,
        body: &Bound<'_, PyAny>,
        html: bool,
        attempts: u8,
    ) -> PyResult<bound::PythonBoundRequest> {
        bound::PythonBoundRequest::new(self.submit_selected(subject, body, html, attempts)?)
    }

    #[pyo3(signature = (subject, body, *, html=false, attempts=1))]
    fn classify(
        &self,
        py: Python<'_>,
        subject: &Bound<'_, PyAny>,
        body: &Bound<'_, PyAny>,
        html: bool,
        attempts: u8,
    ) -> PyResult<String> {
        self.submit(subject, body, html, attempts)?.result(py)
    }

    /// Close the session and signal its active work. This affects all requests.
    fn close(&self) -> PyResult<()> {
        candidate::ensure_process()?;
        match self.runtime.as_ref().ok_or_else(unavailable)? {
            NativeSession::Admitted(slot) => close_slot(slot),
            #[cfg(feature = "synthetic-fixtures")]
            NativeSession::Synthetic(slot) => close_slot(slot),
        }
        Ok(())
    }
}

#[pyfunction]
fn open_classifier() -> PyResult<NativeClassifier> {
    Err(unavailable())
}

// This feature is for a locally built test wheel only. It accepts no caller
// input and cannot be mistaken for an admitted model or shipped by default.
#[cfg(feature = "synthetic-fixtures")]
#[pyfunction]
fn _synthetic_self_test() -> PyResult<String> {
    use fdemailclassifier_core::{
        classifier,
        inference::{Device, FinishReason, Generation, InferenceError, Model},
    };
    struct Fixture;
    impl Model for Fixture {
        fn effective_device(&self) -> Device {
            Device::Cpu
        }
        fn tokenize(&mut self, _: &str) -> Result<Vec<i32>, InferenceError> {
            Ok(vec![1])
        }
        fn generate(&mut self, _: &str, _: u32) -> Result<Vec<u8>, InferenceError> {
            Ok(Vec::new())
        }
        fn generate_checked(&mut self, _: &str, _: u32) -> Result<Generation, InferenceError> {
            Ok(Generation { bytes: br#"{"schema_version":"1","status":"classified","topics":["work"],"priority":"normal","security":{"spam":"unknown","phishing":"unknown","malware":"unknown"},"suggested_action":"review"}"#.to_vec(), finish_reason: FinishReason::EndOfSequence })
        }
    }
    let item = email::from_fields(
        "Synthetic subject",
        "Synthetic body",
        BodyFormat::Plain,
        Limits::default(),
    )
    .map_err(|_| invalid())?;
    let output = classifier::classify(
        &mut Fixture,
        &item,
        Settings::new(1).map_err(|_| invalid())?,
    )
    .map_err(|_| failed())?;
    if output.origin != classifier::Origin::UncalibratedModel {
        return Err(failed());
    }
    serde_json::to_string(&output.classification).map_err(|_| failed())
}

#[cfg(feature = "synthetic-fixtures")]
#[pyfunction]
fn _synthetic_error(kind: &str) -> PyResult<()> {
    let error = match kind {
        "timeout" => runtime::RuntimeError::Timeout,
        "cancelled" => runtime::RuntimeError::Cancelled,
        "busy" => runtime::RuntimeError::Busy,
        "unavailable" => runtime::RuntimeError::Unavailable,
        "input" => runtime::RuntimeError::InputRejected,
        _ => return Err(invalid()),
    };
    Err(runtime_error(error))
}

// Test-only adapter exercises the native request lifecycle without admitting
// models or accepting message content. It is absent from the normal wheel.
#[cfg(feature = "synthetic-fixtures")]
#[pyfunction]
fn _synthetic_request(blocked: bool) -> NativeRequest {
    use std::{
        sync::{
            Arc,
            atomic::{AtomicBool, Ordering},
        },
        thread,
        time::{Duration, Instant},
    };
    let cancelled = Arc::new(AtomicBool::new(false));
    let waiter_flag = Arc::clone(&cancelled);
    NativeRequest {
        pid: std::process::id(),
        wait: Some(Mutex::new(Some(Box::new(move || {
            let deadline = Instant::now() + Duration::from_secs(3);
            while blocked && !waiter_flag.load(Ordering::Acquire) {
                if Instant::now() >= deadline {
                    return Err(runtime::RuntimeError::Timeout);
                }
                thread::sleep(Duration::from_millis(2));
            }
            if waiter_flag.load(Ordering::Acquire) {
                return Err(runtime::RuntimeError::Cancelled);
            }
            serde_json::from_str(r#"{"schema_version":"1","status":"classified","topics":["work"],"priority":"normal","security":{"spam":"unknown","phishing":"unknown","malware":"unknown"},"suggested_action":"review"}"#)
                .map_err(|_| runtime::RuntimeError::ClassificationFailed)
        })))),
        cancel: Some(Box::new(move || cancelled.store(true, Ordering::Release))),
    }
}

// Test-only adapter exercises the selected core worker through the same
// NativeRequest used by the production binding. It accepts no message content.
#[cfg(feature = "synthetic-fixtures")]
#[pyclass(name = "SyntheticStartedSignal")]
struct SyntheticStartedSignal {
    handle: fdemailclassifier_core::runtime::selected::synthetic::SyntheticStartedHandle,
}

#[cfg(feature = "synthetic-fixtures")]
#[pymethods]
impl SyntheticStartedSignal {
    fn started(&self) -> bool {
        self.handle.started()
    }
}

#[cfg(feature = "synthetic-fixtures")]
#[pyfunction]
fn _synthetic_selected_request(blocked: bool) -> PyResult<(NativeRequest, SyntheticStartedSignal)> {
    let request = fdemailclassifier_core::runtime::selected::synthetic::request(blocked)
        .map_err(runtime_error)?;
    let started = SyntheticStartedSignal {
        handle: request.started_handle(),
    };
    let cancellation = request.cancellation_handle();
    Ok((
        NativeRequest {
            pid: std::process::id(),
            wait: Some(Mutex::new(Some(Box::new(move || {
                request.wait_classification()
            })))),
            cancel: Some(Box::new(move || cancellation.cancel())),
        },
        started,
    ))
}

// Test-only session: it cannot admit a model or submit caller-provided mail.
#[cfg(feature = "synthetic-fixtures")]
#[pyfunction]
fn _synthetic_selected_classifier(
    blocked: bool,
) -> PyResult<(NativeClassifier, SyntheticStartedSignal)> {
    let session = fdemailclassifier_core::runtime::selected::synthetic::session(blocked)
        .map_err(runtime_error)?;
    let started = SyntheticStartedSignal {
        handle: session.started_handle(),
    };
    Ok((
        NativeClassifier {
            pid: std::process::id(),
            runtime: Some(NativeSession::Synthetic(Mutex::new(Some(session)))),
        },
        started,
    ))
}

#[pymodule]
fn _native(m: &Bound<'_, PyModule>) -> PyResult<()> {
    candidate::initialize_process();
    let py = m.py();
    m.add(
        "ModelUnavailableError",
        py.get_type::<ModelUnavailableError>(),
    )?;
    m.add("InvalidInputError", py.get_type::<InvalidInputError>())?;
    m.add("ClassificationError", py.get_type::<ClassificationError>())?;
    m.add(
        "NativeContextLimitError",
        py.get_type::<NativeContextLimitError>(),
    )?;
    m.add("BusyError", py.get_type::<BusyError>())?;
    m.add("CancelledError", py.get_type::<CancelledError>())?;
    m.add(
        "StatusAuthenticationError",
        py.get_type::<StatusAuthenticationError>(),
    )?;
    m.add(
        "StatusObservationError",
        py.get_type::<StatusObservationError>(),
    )?;
    m.add_class::<PythonStatusObserver>()?;
    m.add_class::<candidate::PythonCandidate>()?;
    m.add_class::<candidate::PythonNativeBundle>()?;
    m.add_class::<candidate::PythonObservation>()?;
    m.add_function(wrap_pyfunction!(candidate::prepare_candidate, m)?)?;
    m.add_class::<NativeClassifier>()?;
    m.add_class::<NativeRequest>()?;
    m.add_class::<bound::PythonBoundRequest>()?;
    m.add_class::<bound::PythonPendingResult>()?;
    m.add_class::<bound::PythonBoundResult>()?;
    #[cfg(any(target_os = "linux", windows))]
    topics::register(m)?;
    #[cfg(all(
        target_os = "linux",
        target_pointer_width = "64",
        feature = "native-cpu-shared-lora"
    ))]
    quantized::register(m)?;
    m.add_function(wrap_pyfunction!(validate_result, m)?)?;
    m.add_function(wrap_pyfunction!(prepare_fields, m)?)?;
    m.add_function(wrap_pyfunction!(prepare_mime, m)?)?;
    m.add_function(wrap_pyfunction!(open_classifier, m)?)?;
    #[cfg(feature = "synthetic-fixtures")]
    m.add_function(wrap_pyfunction!(_synthetic_self_test, m)?)?;
    #[cfg(feature = "synthetic-fixtures")]
    m.add_function(wrap_pyfunction!(_synthetic_error, m)?)?;
    #[cfg(feature = "synthetic-fixtures")]
    m.add_function(wrap_pyfunction!(_synthetic_request, m)?)?;
    #[cfg(feature = "synthetic-fixtures")]
    m.add_class::<SyntheticStartedSignal>()?;
    #[cfg(feature = "synthetic-fixtures")]
    m.add_function(wrap_pyfunction!(_synthetic_selected_request, m)?)?;
    #[cfg(feature = "synthetic-fixtures")]
    m.add_function(wrap_pyfunction!(_synthetic_selected_classifier, m)?)?;
    #[cfg(feature = "synthetic-fixtures")]
    m.add_function(wrap_pyfunction!(bound::synthetic_bound_classifier, m)?)?;
    Ok(())
}

#[cfg(test)]
mod session_tests {
    use super::{close_slot, with_open};
    use fdemailclassifier_core::runtime::RuntimeError;
    use std::{
        sync::{Arc, Mutex, mpsc},
        thread,
        time::Duration,
    };

    struct Shutdown(mpsc::Sender<()>);
    impl Drop for Shutdown {
        fn drop(&mut self) {
            let _ = self.0.send(());
        }
    }

    #[test]
    fn closing_signals_a_waiter_and_rejects_later_work() {
        let (tx, rx) = mpsc::channel();
        let slot = Mutex::new(Some(Shutdown(tx)));
        let waiter = thread::spawn(move || rx.recv_timeout(Duration::from_secs(2)));
        assert!(with_open(&slot, |_| Ok(())).is_ok());
        close_slot(&slot);
        assert!(waiter.join().unwrap().is_ok());
        assert!(matches!(
            with_open(&slot, |_| Ok(())),
            Err(RuntimeError::Unavailable)
        ));
        close_slot(&slot);
    }

    #[test]
    fn shutdown_runs_without_holding_the_session_lock() {
        struct ReentrantDrop {
            slot: std::sync::Weak<Mutex<Option<ReentrantDrop>>>,
            observed: mpsc::Sender<bool>,
        }
        impl Drop for ReentrantDrop {
            fn drop(&mut self) {
                let unlocked = self
                    .slot
                    .upgrade()
                    .is_some_and(|slot| slot.try_lock().is_ok());
                let _ = self.observed.send(unlocked);
            }
        }
        let (tx, rx) = mpsc::channel();
        let slot = Arc::new_cyclic(|weak| {
            Mutex::new(Some(ReentrantDrop {
                slot: weak.clone(),
                observed: tx,
            }))
        });
        close_slot(&slot);
        assert_eq!(rx.recv_timeout(Duration::from_secs(2)), Ok(true));
    }

    #[test]
    fn poisoned_session_is_not_reused_but_is_still_closed() {
        let (tx, rx) = mpsc::channel();
        let slot = Arc::new(Mutex::new(Some(Shutdown(tx))));
        let copy = Arc::clone(&slot);
        assert!(
            thread::spawn(move || {
                let _guard = copy.lock().unwrap();
                panic!("synthetic poison");
            })
            .join()
            .is_err()
        );
        assert!(matches!(
            with_open(&slot, |_| Ok(())),
            Err(RuntimeError::Unavailable)
        ));
        close_slot(&slot);
        assert!(rx.recv_timeout(Duration::from_secs(2)).is_ok());
    }
}
