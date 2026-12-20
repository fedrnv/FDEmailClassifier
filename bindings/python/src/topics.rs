//! Host-controlled native topics. Trust and publication remain with the host.
use super::{candidate, failed, runtime_error, safe_text, with_open};
use candidate::{OwnedUse, Permit, bytes, ensure_process, invalid, number, rejected, text};
use fdemailclassifier_core::{
    classifier::Settings,
    email::BodyFormat,
    models::selected::{
        SelectedRegistry,
        compact_topics::{CompactTopicsCandidate, MAX_COMPACT_TOPICS_BYTES},
        topics::PreliminaryTopicsCandidate,
    },
    runtime::selected::topics::{
        TopicsBoundResult, TopicsCancellation, TopicsCandidate, TopicsPendingResult, TopicsRequest,
        TopicsRequestReceipt, TopicsRuntime,
    },
};
use pyo3::prelude::*;
use std::{
    path::PathBuf,
    sync::{Arc, Mutex},
};

// An inherited wrapper may contain a locked mutex, channel, or native lease.
// Check the origin before use and leak the inherited copy in a child.
struct Origin<T>(Option<T>);

impl<T> Origin<T> {
    fn new(value: T) -> Self {
        Self(Some(value))
    }

    fn get(&self) -> PyResult<&T> {
        ensure_process()?;
        self.0.as_ref().ok_or_else(rejected)
    }
}

impl<T> Drop for Origin<T> {
    fn drop(&mut self) {
        if !candidate::is_original_process()
            && let Some(value) = self.0.take()
        {
            std::mem::forget(value);
        }
    }
}

struct Held {
    candidate: TopicsCandidate,
    _permit: Permit,
}

#[pyclass(frozen, name = "PreliminaryTopicsCandidate")]
struct PythonTopicsCandidate(Origin<Arc<Held>>);

fn local_path(value: &Bound<'_, PyAny>) -> PyResult<PathBuf> {
    let value = text(value, 4096)?;
    let path = PathBuf::from(value);
    if !path.is_absolute() || value.starts_with("//") || value.starts_with("\\\\") {
        return Err(invalid());
    }
    Ok(path)
}

#[pyfunction]
fn prepare_topics_candidate(
    py: Python<'_>,
    cache_dir: &Bound<'_, PyAny>,
    max_file_bytes: &Bound<'_, PyAny>,
    total_bytes: &Bound<'_, PyAny>,
    manifest: &Bound<'_, PyAny>,
    signed: &Bound<'_, PyAny>,
) -> PyResult<PythonTopicsCandidate> {
    ensure_process()?;
    let path = local_path(cache_dir)?;
    let max_file = number(max_file_bytes)?;
    let total = number(total_bytes)?;
    if max_file == 0 || total < max_file || total > candidate::MAX_SNAPSHOT_BYTES {
        return Err(invalid());
    }
    let max_file = usize::try_from(max_file).map_err(|_| invalid())?;
    let total = usize::try_from(total).map_err(|_| invalid())?;
    let manifest = bytes(manifest, 4096)?.to_vec();
    let signed = OwnedUse::parse(signed)?;
    let permit = Permit::acquire()?;
    let held = py
        .allow_threads(move || {
            let registry = SelectedRegistry::with_budget(&path, max_file, total)?;
            let candidate =
                PreliminaryTopicsCandidate::prepare(&registry, &manifest, &signed.borrowed())?;
            Ok::<_, fdemailclassifier_core::models::RegistryError>(Held {
                candidate: TopicsCandidate::Retained(Arc::new(candidate)),
                _permit: permit,
            })
        })
        .map_err(|_| rejected())?;
    Ok(PythonTopicsCandidate(Origin::new(Arc::new(held))))
}

#[pyfunction]
fn prepare_compact_topics_candidate(
    py: Python<'_>,
    artifact: &Bound<'_, PyAny>,
    signed: &Bound<'_, PyAny>,
) -> PyResult<PythonTopicsCandidate> {
    ensure_process()?;
    let artifact = bytes(artifact, MAX_COMPACT_TOPICS_BYTES)?.to_vec();
    let signed = OwnedUse::parse(signed)?;
    let permit = Permit::acquire()?;
    let held = py
        .allow_threads(move || {
            let candidate = CompactTopicsCandidate::prepare(&artifact, &signed.borrowed())?;
            Ok::<_, fdemailclassifier_core::models::RegistryError>(Held {
                candidate: TopicsCandidate::Compact(Arc::new(candidate)),
                _permit: permit,
            })
        })
        .map_err(|_| rejected())?;
    Ok(PythonTopicsCandidate(Origin::new(Arc::new(held))))
}

#[pymethods]
impl PythonTopicsCandidate {
    #[allow(clippy::too_many_arguments)] // Host bounds are keyword-only.
    #[pyo3(signature = (signed, *, staging_dir=None, context_tokens=None, threads=None,
        queue_capacity=None, request_timeout_seconds=None, startup_timeout_seconds=None))]
    fn start_host_controlled(
        &self,
        py: Python<'_>,
        signed: &Bound<'_, PyAny>,
        staging_dir: Option<&Bound<'_, PyAny>>,
        context_tokens: Option<&Bound<'_, PyAny>>,
        threads: Option<&Bound<'_, PyAny>>,
        queue_capacity: Option<&Bound<'_, PyAny>>,
        request_timeout_seconds: Option<&Bound<'_, PyAny>>,
        startup_timeout_seconds: Option<&Bound<'_, PyAny>>,
    ) -> PyResult<PythonTopicsSession> {
        let held = Arc::clone(self.0.get()?);
        let signed = OwnedUse::parse(signed)?;
        let staging = staging_dir.map(local_path).transpose()?;
        let (config, limits) = candidate::host_limits(
            context_tokens,
            threads,
            queue_capacity,
            request_timeout_seconds,
            startup_timeout_seconds,
        )?;
        let runtime = py
            .allow_threads(move || {
                TopicsRuntime::start_candidate(
                    held.candidate.clone(),
                    &signed.borrowed(),
                    staging,
                    Box::new(held),
                    config,
                    limits,
                )
            })
            .map_err(runtime_error)?;
        Ok(PythonTopicsSession(Origin::new(Mutex::new(Some(runtime)))))
    }
}

#[pyclass(frozen, name = "TopicsSession")]
struct PythonTopicsSession(Origin<Mutex<Option<TopicsRuntime>>>);

fn body_format(html: bool) -> BodyFormat {
    if html {
        BodyFormat::Html
    } else {
        BodyFormat::Plain
    }
}

#[pymethods]
impl PythonTopicsSession {
    #[pyo3(signature = (subject, body, signed, *, html=false, attempts=1))]
    fn submit_bound(
        &self,
        subject: &Bound<'_, PyAny>,
        body: &Bound<'_, PyAny>,
        signed: &Bound<'_, PyAny>,
        html: bool,
        attempts: u8,
    ) -> PyResult<PythonTopicsRequest> {
        let slot = self.0.get()?;
        let subject = safe_text(subject)?;
        let body = safe_text(body)?;
        let signed = OwnedUse::parse(signed)?;
        let settings = Settings::new(attempts).map_err(|_| invalid())?;
        let request = with_open(slot, |runtime| {
            runtime.submit_bound(
                subject,
                body,
                body_format(html),
                &signed.borrowed(),
                settings,
            )
        })
        .map_err(runtime_error)?;
        let cancellation = request.cancellation_handle();
        let receipt = request.receipt();
        Ok(PythonTopicsRequest(Origin::new(RequestState {
            request: Mutex::new(Some(request)),
            cancellation,
            receipt,
        })))
    }

    fn close(&self) -> PyResult<()> {
        super::close_slot(self.0.get()?);
        Ok(())
    }
}

struct RequestState {
    request: Mutex<Option<TopicsRequest>>,
    cancellation: TopicsCancellation,
    receipt: TopicsRequestReceipt,
}

fn take<T>(slot: &Mutex<Option<T>>) -> PyResult<T> {
    slot.lock().map_err(|_| failed())?.take().ok_or_else(failed)
}

#[pyclass(frozen, name = "TopicsBoundRequest")]
struct PythonTopicsRequest(Origin<RequestState>);

#[pymethods]
impl PythonTopicsRequest {
    fn wait(&self, py: Python<'_>) -> PyResult<PythonTopicsPending> {
        let request = take(&self.0.get()?.request)?;
        let pending = py
            .allow_threads(move || request.wait())
            .map_err(runtime_error)?;
        Ok(PythonTopicsPending(Origin::new(Mutex::new(Some(pending)))))
    }

    fn cancel(&self) -> PyResult<()> {
        self.0.get()?.cancellation.cancel();
        Ok(())
    }
}

#[pyclass(frozen, name = "TopicsPendingBoundResult")]
struct PythonTopicsPending(Origin<Mutex<Option<TopicsPendingResult>>>);

#[pymethods]
impl PythonTopicsPending {
    #[pyo3(signature = (subject, body, candidate, signed, *, request, html=false))]
    fn bind(
        &self,
        subject: &Bound<'_, PyAny>,
        body: &Bound<'_, PyAny>,
        candidate: PyRef<'_, PythonTopicsCandidate>,
        signed: &Bound<'_, PyAny>,
        request: PyRef<'_, PythonTopicsRequest>,
        html: bool,
    ) -> PyResult<PythonTopicsResult> {
        let pending = take(self.0.get()?)?;
        let held = candidate.0.get()?;
        let signed = OwnedUse::parse(signed)?;
        let result = pending
            .bind_candidate(
                safe_text(subject)?,
                safe_text(body)?,
                body_format(html),
                &request.0.get()?.receipt,
                &held.candidate,
                &signed.borrowed(),
            )
            .map_err(runtime_error)?;
        Ok(PythonTopicsResult(Origin::new(result)))
    }
}

#[pyclass(frozen, name = "TopicsBoundResult")]
struct PythonTopicsResult(Origin<TopicsBoundResult>);

#[pymethods]
impl PythonTopicsResult {
    fn classification_json(&self, signed: &Bound<'_, PyAny>) -> PyResult<String> {
        let result = self.0.get()?;
        let signed = OwnedUse::parse(signed)?;
        let classification = result
            .classification(&signed.borrowed())
            .map_err(runtime_error)?;
        serde_json::to_string(classification).map_err(|_| failed())
    }
}

pub(super) fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<PythonTopicsCandidate>()?;
    m.add_class::<PythonTopicsSession>()?;
    m.add_class::<PythonTopicsRequest>()?;
    m.add_class::<PythonTopicsPending>()?;
    m.add_class::<PythonTopicsResult>()?;
    m.add_function(wrap_pyfunction!(prepare_topics_candidate, m)?)?;
    m.add_function(wrap_pyfunction!(prepare_compact_topics_candidate, m)?)
}
