// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
//! Host-controlled access to the shared quantized CPU worker.
//!
//! This interface does not admit a model, establish legal rights or authorize
//! publication. The host must independently establish issuer trust, reliable
//! time, current status and rollback protection, input permission, consent,
//! lease and an atomic publication fence. A caller-selected signing key and
//! point-in-time checks are not a trust anchor. No model is downloaded here.
//!
//! The host's observation callback must be bounded and must not hold locks
//! needed by callers waiting for this worker. It receives no email or model
//! handle. A blocked callback or native open cannot be forcibly interrupted;
//! snapshots, guard and permits remain held until the worker actually exits.
//! The supplied guard and callback captures must be nonblocking to drop, safe
//! in their origin process, and must not require Python's GIL or execute
//! untrusted code on destruction. The callback can be dropped on the worker.
//! An inherited host interface rejects use after `fork` until `exec`; this is
//! not a general guarantee that arbitrary application code is fork-safe.

use super::{
    Limits, QuantizedBoundClassification, QuantizedReceiptBoundClassification,
    QuantizedRecheckRequest, QuantizedRequest, QuantizedRequestReceipt, RuntimeError,
    SelectedCancellationHandle, SelectedModelProfile, SelectedRuntime, SharedRequestError,
};
use crate::classifier::Settings;
use crate::email::PreparedEmail;
use crate::inference::Configuration;
use crate::models::{
    BudgetStatus, RegistryError,
    selected::{
        SelectedRegistry,
        manifest::{
            ManifestSelection,
            shared::{
                SharedSelection,
                quantized::{OwnedUsePair, QuantizedPrepared},
            },
        },
        use_authority::{OwnedSignedUse, SignedUseInputs},
    },
};
use crate::schema::Classification;
use std::path::Path;

/// A process-bound snapshot registry. The host interface rejects use after
/// `fork`; start a fresh executable with `exec` before using it in a child.
///
/// ```compile_fail
/// use fdemailclassifier_core::runtime::selected::quantized_host_v1::HostRegistry;
/// let _registry = HostRegistry {};
/// ```
pub struct HostRegistry {
    inner: Option<SelectedRegistry>,
    pid: u32,
}

impl HostRegistry {
    /// Create a Linux sealed-snapshot registry with explicit per-file and total limits.
    pub fn new(
        cache: &Path,
        max_file_bytes: usize,
        total_bytes: usize,
    ) -> Result<Self, RegistryError> {
        if !super::host_process::is_origin() {
            return Err(RegistryError::Unavailable);
        }
        Ok(Self {
            inner: Some(SelectedRegistry::with_shared_linux_model_snapshots(
                cache,
                max_file_bytes,
                total_bytes,
            )?),
            pid: std::process::id(),
        })
    }

    /// Return the current retained snapshot budget for this process.
    pub fn budget_status(&self) -> Result<BudgetStatus, RegistryError> {
        if !super::host_process::is_origin() || self.pid != std::process::id() {
            return Err(RegistryError::Unavailable);
        }
        self.inner
            .as_ref()
            .ok_or(RegistryError::Unavailable)?
            .budget_status()
    }
}

impl Drop for HostRegistry {
    fn drop(&mut self) {
        if self.pid != std::process::id() {
            if let Some(inner) = self.inner.take() {
                std::mem::forget(inner);
            }
        }
    }
}

/// A bounded owned pair for one host observation. It is not proof of trust.
/// Both document sizes are checked before either is copied.
pub struct HostUsePair {
    inner: OwnedUsePair,
}

impl HostUsePair {
    /// Copy the two separately signed uses after checking their document sizes.
    pub fn new(
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
    ) -> Result<Self, RegistryError> {
        OwnedSignedUse::check_borrowed(original)?;
        OwnedSignedUse::check_borrowed(derivative)?;
        Ok(Self {
            inner: OwnedUsePair::new(
                OwnedSignedUse::from_borrowed(original)?,
                OwnedSignedUse::from_borrowed(derivative)?,
            ),
        })
    }
}

/// Exact retained candidate, not an admission or rights decision.
///
/// ```compile_fail
/// use fdemailclassifier_core::runtime::selected::quantized_host_v1::HostCandidate;
/// let _candidate = HostCandidate {};
/// ```
pub struct HostCandidate {
    inner: QuantizedPrepared,
}

impl HostCandidate {
    /// Verify the supplied signed scopes and retain the requested subset of
    /// shared snapshots. The registry must use Linux shared sealed snapshots.
    /// The host must authenticate the selection and supply trusted use inputs.
    #[allow(clippy::too_many_arguments)]
    pub fn prepare(
        registry: &HostRegistry,
        selection: &ManifestSelection,
        manifest: &[u8],
        description: &[u8],
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
        lineage: &[u8],
        profile: SelectedModelProfile,
    ) -> Result<Self, RegistryError> {
        if !super::host_process::is_origin() || registry.pid != std::process::id() {
            return Err(RegistryError::Unavailable);
        }
        let registry = registry.inner.as_ref().ok_or(RegistryError::Unavailable)?;
        let selection = SharedSelection::from_selection(selection, manifest)?;
        let inner = selection.prepare_quantized(
            registry,
            description,
            original,
            derivative,
            lineage,
            profile,
        )?;
        Ok(Self { inner })
    }

    /// Start a fixed CPU worker using fresh observations from the trusted host.
    pub fn start<F>(
        self,
        mut source: F,
        guard: Box<dyn Send>,
        config: Configuration,
        limits: Limits,
    ) -> Result<HostSession, RuntimeError>
    where
        F: FnMut() -> Result<HostUsePair, RegistryError> + Send + 'static,
    {
        if !super::host_process::is_origin() || self.inner.origin_pid() != std::process::id() {
            // The inherited source and host guard may own locked state.
            std::mem::forget(source);
            std::mem::forget(guard);
            return Err(RuntimeError::Unavailable);
        }
        let runtime = SelectedRuntime::start_shared(
            self.inner,
            Box::new(move || source().map(|value| value.inner)),
            guard,
            config,
            limits,
        )?;
        Ok(HostSession { runtime })
    }

    /// Start a CPU worker that can retry a strict-context request once at a
    /// larger context and restores the smaller session before returning.
    pub fn start_adaptive<F>(
        self,
        mut source: F,
        guard: Box<dyn Send>,
        small: Configuration,
        large: Configuration,
        limits: Limits,
    ) -> Result<HostSession, RuntimeError>
    where
        F: FnMut() -> Result<HostUsePair, RegistryError> + Send + 'static,
    {
        if !super::host_process::is_origin() || self.inner.origin_pid() != std::process::id() {
            std::mem::forget(source);
            std::mem::forget(guard);
            return Err(RuntimeError::Unavailable);
        }
        let runtime = SelectedRuntime::start_shared_adaptive(
            self.inner,
            Box::new(move || source().map(|value| value.inner)),
            guard,
            small,
            large,
            limits,
        )?;
        Ok(HostSession { runtime })
    }
}

/// A bounded CPU session with no mailbox side effects.
pub struct HostSession {
    runtime: SelectedRuntime,
}

impl HostSession {
    /// Submit an exact prepared input. `strict_context` preserves the distinct
    /// context-limit result and enables the optional adaptive retry.
    pub fn submit(
        &self,
        email: PreparedEmail,
        settings: Settings,
        strict_context: bool,
    ) -> Result<HostRequest, RuntimeError> {
        Ok(HostRequest {
            inner: self
                .runtime
                .submit_quantized_bound(email, settings, strict_context)?,
        })
    }
}

/// A single request with a one-use receipt.
pub struct HostRequest {
    inner: QuantizedRequest,
}

/// A unique receipt for one request; it cannot be cloned.
pub struct HostReceipt {
    inner: QuantizedRequestReceipt,
}

/// A result from the actual quantized worker, awaiting its exact receipt.
///
/// ```compile_fail
/// use fdemailclassifier_core::runtime::selected::quantized_host_v1::HostResult;
/// let _result = HostResult {};
/// ```
pub struct HostResult {
    inner: QuantizedBoundClassification,
}

/// A receipt-bound result; not a current authorization or publication fence.
pub struct HostReceiptBoundResult {
    inner: QuantizedReceiptBoundClassification,
}

/// An asynchronous same-worker recheck with a bounded deadline.
pub struct HostRecheck {
    inner: QuantizedRecheckRequest,
}

/// Request failure without message, model or path details.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum HostRequestError {
    /// The native context cannot fit this strict request.
    NativeContextLimit,
    /// An existing bounded runtime failure.
    Runtime(RuntimeError),
}

impl std::fmt::Display for HostRequestError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::NativeContextLimit => f.write_str("native context limit"),
            Self::Runtime(error) => std::fmt::Display::fmt(error, f),
        }
    }
}
impl std::error::Error for HostRequestError {}

impl HostRequest {
    /// Take this request's receipt at most once.
    pub fn take_receipt(&mut self) -> Option<HostReceipt> {
        self.inner.take_receipt().map(|inner| HostReceipt { inner })
    }
    /// Obtain a cancellation handle while still in the origin process.
    pub fn cancellation_handle(&self) -> Option<SelectedCancellationHandle> {
        self.inner.cancellation_handle()
    }
    /// Wait for a complete result; cancellation and deadline take precedence.
    pub fn wait(self) -> Result<HostResult, HostRequestError> {
        self.inner
            .wait()
            .map(|inner| HostResult { inner })
            .map_err(|error| match error {
                SharedRequestError::NativeContextLimit => HostRequestError::NativeContextLimit,
                SharedRequestError::Runtime(error) => HostRequestError::Runtime(error),
            })
    }
}

impl HostReceipt {
    /// Consume both objects and match the exact prepared input.
    pub fn bind(
        self,
        result: HostResult,
        input: &PreparedEmail,
    ) -> Result<HostReceiptBoundResult, RuntimeError> {
        Ok(HostReceiptBoundResult {
            inner: self.inner.bind(result.inner, input)?,
        })
    }
}

impl HostReceiptBoundResult {
    /// Inspect the advisory classification in its origin process.
    pub fn classification(&self) -> Result<&Classification, RuntimeError> {
        self.inner.classification()
    }
    /// Queue a fresh same-worker check without preparing a second model copy.
    /// The host must separately fence current authorization and publication.
    pub fn begin_recheck(&self, session: &HostSession) -> Result<HostRecheck, RuntimeError> {
        Ok(HostRecheck {
            inner: self.inner.begin_worker_recheck(&session.runtime)?,
        })
    }
}

impl HostRecheck {
    /// Obtain a cancellation handle while still in the origin process.
    pub fn cancellation_handle(&self) -> Option<SelectedCancellationHandle> {
        self.inner.cancellation_handle()
    }
    /// Wait for the point-in-time check, with cancellation and deadline precedence.
    pub fn wait(self) -> Result<(), RuntimeError> {
        self.inner.wait()
    }
}
