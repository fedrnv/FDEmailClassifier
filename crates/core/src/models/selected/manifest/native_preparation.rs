//! Protected preparation from one retained preliminary observation.
//!
//! It does not authenticate the caller's trust inputs, establish rights or
//! produce an admitted model. A signed observation can become stale at once.

use super::{Component, PreliminaryVerifiedUse, RegistryError, SelectedSnapshot};
use crate::classifier::{
    EvaluatedPrompt,
    security::{SecurityCalibration, SecurityHead, Specialist},
};
use std::sync::Arc;
use std::sync::atomic::Ordering;

#[cfg(target_os = "linux")]
type NativeModels = super::LinuxSelectedSnapshot;
#[cfg(windows)]
type NativeModels = super::WindowsSelectedSnapshot;

/// Protected, opaque components tied to one retained preliminary candidate.
///
/// This object is **not** admission, an active model, or proof of current
/// authority. Its caller supplies trust inputs and must recheck current status
/// at use and publication. It exposes no model handles, paths or classifier.
/// One bundle or in-flight preparation is allowed per candidate. The registry
/// budget covers retained and staged model bytes, not all heap, handles, native
/// contexts, other registries or process RSS. On Windows `directory` must be
/// host-controlled. Do not use an inherited bundle after fork.
///
/// ```compile_fail
/// use fdemailclassifier_core::models::selected::manifest::PreliminaryNativeBundle;
/// fn forge() -> PreliminaryNativeBundle { PreliminaryNativeBundle { inner: None, pid: 0 } }
/// ```
/// A preliminary bundle is not an admitted runtime:
/// ```compile_fail
/// use fdemailclassifier_core::{models::selected::manifest::PreliminaryNativeBundle,
///     inference::Configuration, runtime::{Limits, selected::SelectedRuntime}};
/// fn open(bundle: PreliminaryNativeBundle, config: Configuration, limits: Limits) {
///     let _ = SelectedRuntime::start(bundle, config, limits);
/// }
/// ```
/// An observation cannot outlive this bundle:
/// ```compile_fail
/// use fdemailclassifier_core::models::selected::{manifest::{PreliminaryNativeBundle, PreliminaryVerifiedUse},
///     use_authority::SignedUseInputs};
/// fn escape(bundle: PreliminaryNativeBundle, signed: &SignedUseInputs<'_>) -> PreliminaryVerifiedUse<'static> {
///     let observed = bundle.recheck(signed).unwrap();
///     drop(bundle);
///     observed
/// }
/// ```
pub struct PreliminaryNativeBundle {
    inner: Option<NativeBundleInner>,
    pid: u32,
}

// Slot is last: its permit outlives all prepared native components.
#[allow(dead_code)] // consumed by a future, independently admitted bridge
pub(crate) struct NativeBundleInner {
    pub(crate) models: NativeModels,
    pub(crate) prompt_833: Arc<EvaluatedPrompt>,
    pub(crate) prompt_1234: Arc<EvaluatedPrompt>,
    pub(crate) spam_head: SecurityHead,
    pub(crate) phishing_head: SecurityHead,
    pub(crate) spam_calibration: SecurityCalibration,
    pub(crate) phishing_calibration: SecurityCalibration,
    pub(crate) binding: crate::runtime::selected::SelectedExecutionBinding,
    pub(crate) slot: Arc<PreparationSlot>,
}

pub(crate) struct PreparationSlot {
    candidate: Option<Arc<super::PreliminaryLanguageBoundCandidate>>,
    pid: u32,
}

impl PreparationSlot {
    fn acquire(
        candidate: &Arc<super::PreliminaryLanguageBoundCandidate>,
    ) -> Result<Self, RegistryError> {
        let pid = std::process::id();
        if candidate.origin_pid != pid {
            return Err(RegistryError::Unavailable);
        }
        candidate
            .native_preparation_active
            .compare_exchange(false, true, Ordering::AcqRel, Ordering::Acquire)
            .map_err(|_| RegistryError::Conflict)?;
        Ok(Self {
            candidate: Some(Arc::clone(candidate)),
            pid,
        })
    }
}

impl Drop for PreparationSlot {
    fn drop(&mut self) {
        if let Some(candidate) = self.candidate.take() {
            if self.pid != std::process::id() {
                // Inherited synchronization objects may have been held by a
                // vanished thread. Let process exit reclaim the child copy.
                std::mem::forget(candidate);
            } else {
                candidate
                    .native_preparation_active
                    .store(false, Ordering::Release);
            }
        }
    }
}

impl Drop for PreliminaryNativeBundle {
    fn drop(&mut self) {
        if self.pid != std::process::id()
            && let Some(inner) = self.inner.take()
        {
            std::mem::forget(inner);
        }
    }
}

impl PreliminaryNativeBundle {
    /// Transfer the retained components internally without granting admission.
    /// The caller must retain the slot until every native model has stopped.
    #[cfg(test)]
    pub(crate) fn into_inner(mut self) -> Result<NativeBundleInner, RegistryError> {
        if self.pid != std::process::id() {
            return Err(RegistryError::Unavailable);
        }
        self.inner.take().ok_or(RegistryError::Unavailable)
    }

    /// Recheck the retained candidate against independently supplied status.
    /// The caller still owns issuer trust, clock, freshness and rights.
    pub fn recheck<'a>(
        &'a self,
        signed: &super::use_authority::SignedUseInputs<'_>,
    ) -> Result<super::PreliminaryVerifiedUse<'a>, RegistryError> {
        if self.pid != std::process::id() {
            return Err(RegistryError::Unavailable);
        }
        self.inner
            .as_ref()
            .and_then(|inner| inner.slot.candidate.as_ref())
            .ok_or(RegistryError::Unavailable)?
            .observe_verified_use(signed)
    }

    /// Prepare Linux sealed files from the exact retained candidate.
    #[cfg(target_os = "linux")]
    pub fn prepare(
        candidate: &Arc<super::PreliminaryLanguageBoundCandidate>,
        signed: &super::use_authority::SignedUseInputs<'_>,
    ) -> Result<Self, RegistryError> {
        Self::prepare_inner(candidate, signed, |observation| prepare(observation))
    }

    /// Prepare Windows protected files in a trusted host-controlled directory.
    #[cfg(windows)]
    pub fn prepare(
        candidate: &Arc<super::PreliminaryLanguageBoundCandidate>,
        signed: &super::use_authority::SignedUseInputs<'_>,
        directory: &std::path::Path,
    ) -> Result<Self, RegistryError> {
        Self::prepare_inner(candidate, signed, |observation| {
            prepare(observation, directory)
        })
    }

    fn prepare_inner<F>(
        candidate: &Arc<super::PreliminaryLanguageBoundCandidate>,
        signed: &super::use_authority::SignedUseInputs<'_>,
        prepare_native: F,
    ) -> Result<Self, RegistryError>
    where
        F: for<'a, 'b> FnOnce(
            &'a super::PreliminaryVerifiedUse<'b>,
        ) -> Result<PreparedNative<'a, 'b>, RegistryError>,
    {
        let slot = PreparationSlot::acquire(candidate)?;
        let (
            models,
            prompt_833,
            prompt_1234,
            spam_head,
            phishing_head,
            spam_calibration,
            phishing_calibration,
            binding,
        ) = {
            let observation = slot
                .candidate
                .as_ref()
                .ok_or(RegistryError::Unavailable)?
                .observe_verified_use(signed)?;
            let prepared = prepare_native(&observation)?;
            let binding = crate::runtime::selected::SelectedExecutionBinding::from_observation(
                prepared.observation,
            );
            (
                prepared.models,
                prepared.prompt_833,
                prepared.prompt_1234,
                prepared.spam_head,
                prepared.phishing_head,
                prepared.spam_calibration,
                prepared.phishing_calibration,
                binding,
            )
        };
        Ok(Self {
            inner: Some(NativeBundleInner {
                models,
                prompt_833,
                prompt_1234,
                spam_head,
                phishing_head,
                spam_calibration,
                phishing_calibration,
                binding,
                slot: Arc::new(slot),
            }),
            pid: std::process::id(),
        })
    }
}

/// Every component is obtained from the observation's one retained snapshot.
/// This object and its fields are crate-private and never confer admission.
pub(crate) struct PreparedNative<'observation, 'candidate> {
    pub(crate) observation: &'observation PreliminaryVerifiedUse<'candidate>,
    pub(crate) models: NativeModels,
    pub(crate) prompt_833: Arc<EvaluatedPrompt>,
    pub(crate) prompt_1234: Arc<EvaluatedPrompt>,
    pub(crate) spam_head: SecurityHead,
    pub(crate) phishing_head: SecurityHead,
    pub(crate) spam_calibration: SecurityCalibration,
    pub(crate) phishing_calibration: SecurityCalibration,
}

struct Parsed {
    prompt_833: Arc<EvaluatedPrompt>,
    prompt_1234: Arc<EvaluatedPrompt>,
    spam_head: SecurityHead,
    phishing_head: SecurityHead,
    spam_calibration: SecurityCalibration,
    phishing_calibration: SecurityCalibration,
}

fn parse(snapshot: &SelectedSnapshot, language: &str) -> Result<Parsed, RegistryError> {
    if snapshot.language() != language {
        return Err(RegistryError::IntegrityMismatch);
    }
    let prompt = |role: Component, expected: String| {
        EvaluatedPrompt::from_json(snapshot.component(role).bytes(), &expected)
            .map(Arc::new)
            .map_err(|_| RegistryError::ValidationRejected)
    };
    let prompt_833 = prompt(
        Component::Prompt833,
        snapshot.prompt_833_canonical().to_hex(),
    )?;
    let prompt_1234 = prompt(
        Component::Prompt1234,
        snapshot.prompt_1234_canonical().to_hex(),
    )?;
    let head = |role: Component| {
        let part = snapshot.component(role);
        SecurityHead::from_safetensors(part.bytes(), &part.digest().to_hex())
            .map_err(|_| RegistryError::ValidationRejected)
    };
    let spam_head = head(Component::SpamHead)?;
    let phishing_head = head(Component::PhishingHead)?;
    let calibration = |role: Component, head: &SecurityHead, specialist| {
        let part = snapshot.component(role);
        SecurityCalibration::from_json(
            part.bytes(),
            &part.digest().to_hex(),
            head,
            specialist,
            language,
        )
        .map_err(|_| RegistryError::ValidationRejected)
    };
    let spam_calibration = calibration(Component::SpamCalibration, &spam_head, Specialist::Spam)?;
    let phishing_calibration = calibration(
        Component::PhishingCalibration,
        &phishing_head,
        Specialist::Phishing,
    )?;
    Ok(Parsed {
        prompt_833,
        prompt_1234,
        spam_head,
        phishing_head,
        spam_calibration,
        phishing_calibration,
    })
}

fn finish<'observation, 'candidate>(
    observation: &'observation PreliminaryVerifiedUse<'candidate>,
    models: NativeModels,
    parsed: Parsed,
) -> Result<PreparedNative<'observation, 'candidate>, RegistryError> {
    let candidate = observation.candidate();
    if models.provider_833().digest() != candidate.component_digest(Component::Provider833)
        || models.provider_1234().digest() != candidate.component_digest(Component::Provider1234)
        || models.base_encoder().digest() != candidate.component_digest(Component::BaseEncoder)
    {
        return Err(RegistryError::IntegrityMismatch);
    }
    Ok(PreparedNative {
        observation,
        models,
        prompt_833: parsed.prompt_833,
        prompt_1234: parsed.prompt_1234,
        spam_head: parsed.spam_head,
        phishing_head: parsed.phishing_head,
        spam_calibration: parsed.spam_calibration,
        phishing_calibration: parsed.phishing_calibration,
    })
}

#[cfg(target_os = "linux")]
pub(crate) fn prepare<'observation, 'candidate>(
    observation: &'observation PreliminaryVerifiedUse<'candidate>,
) -> Result<PreparedNative<'observation, 'candidate>, RegistryError> {
    let snapshot = &observation.candidate.candidate.bundle;
    let parsed = parse(snapshot, observation.language())?;
    let models = snapshot.seal_for_native()?;
    finish(observation, models, parsed)
}

#[cfg(windows)]
pub(crate) fn prepare<'observation, 'candidate>(
    observation: &'observation PreliminaryVerifiedUse<'candidate>,
    directory: &std::path::Path,
) -> Result<PreparedNative<'observation, 'candidate>, RegistryError> {
    let snapshot = &observation.candidate.candidate.bundle;
    let parsed = parse(snapshot, observation.language())?;
    let models = snapshot.windows_for_native(directory)?;
    finish(observation, models, parsed)
}
