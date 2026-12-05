//! Opaque selected-worker results. These are not grants or publication fences.
use super::{candidate, email, failed, invalid, runtime_error, safe_text};
use fdemailclassifier_core::{
    email::{BodyFormat, Limits},
    runtime::selected::{
        BoundClassification, ReceiptBoundClassification, SelectedCancellationHandle,
        SelectedRequest, SelectedRequestReceipt,
    },
};
use pyo3::prelude::*;
use std::sync::{Arc, Mutex};

type Pending = (SelectedRequestReceipt, BoundClassification);

/// A request and its unique receipt. Neither can be constructed from Python.
#[pyclass(name = "BoundRequest")]
pub(super) struct PythonBoundRequest {
    pid: u32,
    request: Option<Mutex<Option<(SelectedRequest, SelectedRequestReceipt)>>>,
    cancel: Option<SelectedCancellationHandle>,
}

impl PythonBoundRequest {
    pub(super) fn new(mut request: SelectedRequest) -> PyResult<Self> {
        let receipt = request.take_receipt().ok_or_else(super::unavailable)?;
        let cancel = request.cancellation_handle();
        Ok(Self {
            pid: std::process::id(),
            request: Some(Mutex::new(Some((request, receipt)))),
            cancel: Some(cancel),
        })
    }
}

// After fork another, vanished thread may have owned an inherited mutex or
// channel. Never inspect or destroy those synchronization objects in the child.
impl Drop for PythonBoundRequest {
    fn drop(&mut self) {
        if self.pid != std::process::id() {
            if let Some(value) = self.request.take() {
                std::mem::forget(value);
            }
            if let Some(value) = self.cancel.take() {
                std::mem::forget(value);
            }
        }
    }
}

#[pymethods]
impl PythonBoundRequest {
    fn wait(&self, py: Python<'_>) -> PyResult<PythonPendingResult> {
        candidate::ensure_process()?;
        let (request, receipt) = self
            .request
            .as_ref()
            .ok_or_else(failed)?
            .lock()
            .map_err(|_| failed())?
            .take()
            .ok_or_else(failed)?;
        let result = py
            .allow_threads(move || request.wait_bound_classification())
            .map_err(runtime_error)?;
        Ok(PythonPendingResult {
            pid: std::process::id(),
            pending: Some(Mutex::new(Some((receipt, result)))),
        })
    }

    fn cancel(&self) -> PyResult<()> {
        candidate::ensure_process()?;
        self.cancel.as_ref().ok_or_else(failed)?.cancel();
        Ok(())
    }

    #[cfg(feature = "synthetic-fixtures")]
    fn _synthetic_wait_taken(&self) -> PyResult<bool> {
        candidate::ensure_process()?;
        Ok(self
            .request
            .as_ref()
            .ok_or_else(failed)?
            .lock()
            .map_err(|_| failed())?
            .is_none())
    }
}

/// Opaque output awaiting its exact input and a newly verified observation.
#[pyclass(name = "PendingBoundResult")]
pub(super) struct PythonPendingResult {
    pid: u32,
    pending: Option<Mutex<Option<Pending>>>,
}

impl Drop for PythonPendingResult {
    fn drop(&mut self) {
        if self.pid != std::process::id()
            && let Some(value) = self.pending.take()
        {
            std::mem::forget(value);
        }
    }
}

#[pymethods]
impl PythonPendingResult {
    #[pyo3(signature = (subject, body, candidate, signed, *, html=false, model_roles=None))]
    fn bind(
        &self,
        subject: &Bound<'_, PyAny>,
        body: &Bound<'_, PyAny>,
        candidate: PyRef<'_, candidate::PythonCandidate>,
        signed: &Bound<'_, PyAny>,
        html: bool,
        model_roles: Option<&Bound<'_, PyAny>>,
    ) -> PyResult<PythonBoundResult> {
        candidate::ensure_process()?;
        let profile = super::profile::parse(model_roles)?;
        let (receipt, result) = self
            .pending
            .as_ref()
            .ok_or_else(failed)?
            .lock()
            .map_err(|_| failed())?
            .take()
            .ok_or_else(failed)?;
        let format = if html {
            BodyFormat::Html
        } else {
            BodyFormat::Plain
        };
        let input = email::from_fields(
            safe_text(subject)?,
            safe_text(body)?,
            format,
            Limits::default(),
        )
        .map_err(|_| invalid())?;
        let held = candidate.held()?;
        let result = receipt.bind(result, &input).map_err(runtime_error)?;
        if !held.with_verified(signed, |observation| {
            result.matches_observation_with_profile(observation, profile)
        })? {
            return Err(super::unavailable());
        }
        Ok(PythonBoundResult { held, result })
    }
}

/// Retains the exact candidate. Callers must provide fresh trusted status each
/// time they inspect the value and enforce their own atomic publication fence.
#[pyclass(frozen, name = "BoundResult")]
pub(super) struct PythonBoundResult {
    held: Arc<candidate::HeldCandidate>,
    result: ReceiptBoundClassification,
}

#[pymethods]
impl PythonBoundResult {
    #[pyo3(signature = (signed, *, model_roles=None))]
    fn classification_json(
        &self,
        signed: &Bound<'_, PyAny>,
        model_roles: Option<&Bound<'_, PyAny>>,
    ) -> PyResult<String> {
        candidate::ensure_process()?;
        let profile = super::profile::parse(model_roles)?;
        if !self.held.with_verified(signed, |observation| {
            self.result
                .matches_observation_with_profile(observation, profile)
        })? {
            return Err(super::unavailable());
        }
        serde_json::to_string(self.result.classification()).map_err(|_| failed())
    }
}

#[cfg(feature = "synthetic-fixtures")]
#[pyfunction(name = "_synthetic_bound_classifier")]
#[pyo3(signature = (candidate, signed, blocked, *, model_roles=None))]
pub(super) fn synthetic_bound_classifier(
    candidate: PyRef<'_, candidate::PythonCandidate>,
    signed: &Bound<'_, PyAny>,
    blocked: bool,
    model_roles: Option<&Bound<'_, PyAny>>,
) -> PyResult<(super::NativeClassifier, super::SyntheticStartedSignal)> {
    use fdemailclassifier_core::runtime::selected::{SelectedExecutionBinding, synthetic};
    let profile = super::profile::parse(model_roles)?;
    let held = candidate.held()?;
    let binding = held.with_verified(signed, SelectedExecutionBinding::from_observation)?;
    let session =
        synthetic::bound_session_with_profile(blocked, binding, profile).map_err(runtime_error)?;
    let started = super::SyntheticStartedSignal {
        handle: session.started_handle(),
    };
    Ok((
        super::NativeClassifier {
            pid: std::process::id(),
            runtime: Some(super::NativeSession::Synthetic(Mutex::new(Some(session)))),
        },
        started,
    ))
}
