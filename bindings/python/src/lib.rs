// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
//! Local Python adapter. Model admission remains owned by the core.

use fdemailclassifier_core::{
    classifier::Settings,
    email::{self, BodyFormat, Limits},
    inference::Configuration,
    runtime::{
        self,
        selected::{AdmittedSelectedBundle, SelectedRuntime},
    },
    schema::Classification,
};
use pyo3::{
    create_exception,
    exceptions::{PyRuntimeError, PyTimeoutError, PyValueError},
    prelude::*,
    types::{PyBytes, PyString},
};

create_exception!(_native, ModelUnavailableError, PyRuntimeError);
create_exception!(_native, InvalidInputError, PyValueError);
create_exception!(_native, ClassificationError, PyRuntimeError);
create_exception!(_native, BusyError, PyRuntimeError);
create_exception!(_native, CancelledError, PyRuntimeError);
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

/// The core owns admission. This constructor is for a future trusted Rust
/// admission bridge, not an exposed Python function or a path-based bypass.
#[pyclass(name = "NativeClassifier")]
pub struct NativeClassifier {
    runtime: SelectedRuntime,
}

impl NativeClassifier {
    pub fn from_admitted(
        bundle: AdmittedSelectedBundle,
        config: Configuration,
        limits: runtime::Limits,
    ) -> Result<Self, runtime::RuntimeError> {
        Ok(Self {
            runtime: SelectedRuntime::start(bundle, config, limits)?,
        })
    }
}

#[pymethods]
impl NativeClassifier {
    #[pyo3(signature = (subject, body, *, html=false, attempts=1))]
    fn classify(
        &self,
        py: Python<'_>,
        subject: &Bound<'_, PyAny>,
        body: &Bound<'_, PyAny>,
        html: bool,
        attempts: u8,
    ) -> PyResult<String> {
        let subject = safe_text(subject)?;
        let body = safe_text(body)?;
        let format = if html {
            BodyFormat::Html
        } else {
            BodyFormat::Plain
        };
        let item =
            email::from_fields(subject, body, format, Limits::default()).map_err(|_| invalid())?;
        let settings = Settings::new(attempts).map_err(|_| invalid())?;
        let request = self.runtime.submit(item, settings).map_err(runtime_error)?;
        let result = py
            .allow_threads(move || request.wait_classification())
            .map_err(runtime_error)?;
        serde_json::to_string(&result).map_err(|_| failed())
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

#[pymodule]
fn _native(m: &Bound<'_, PyModule>) -> PyResult<()> {
    let py = m.py();
    m.add(
        "ModelUnavailableError",
        py.get_type::<ModelUnavailableError>(),
    )?;
    m.add("InvalidInputError", py.get_type::<InvalidInputError>())?;
    m.add("ClassificationError", py.get_type::<ClassificationError>())?;
    m.add("BusyError", py.get_type::<BusyError>())?;
    m.add("CancelledError", py.get_type::<CancelledError>())?;
    m.add_class::<NativeClassifier>()?;
    m.add_function(wrap_pyfunction!(validate_result, m)?)?;
    m.add_function(wrap_pyfunction!(prepare_fields, m)?)?;
    m.add_function(wrap_pyfunction!(prepare_mime, m)?)?;
    m.add_function(wrap_pyfunction!(open_classifier, m)?)?;
    #[cfg(feature = "synthetic-fixtures")]
    m.add_function(wrap_pyfunction!(_synthetic_self_test, m)?)?;
    #[cfg(feature = "synthetic-fixtures")]
    m.add_function(wrap_pyfunction!(_synthetic_error, m)?)?;
    Ok(())
}
