//! Protected preparation from one retained preliminary observation.
//!
//! It does not authenticate the caller's trust inputs, establish rights or
//! produce an admitted model. A signed observation can become stale at once.

use super::{Component, LanguageCandidate, PreliminaryVerifiedUse, RegistryError};
use crate::classifier::{
    EvaluatedPrompt,
    security::{SecurityCalibration, SecurityHead, Specialist},
};
use std::sync::Arc;
use std::sync::atomic::Ordering;

#[cfg(target_os = "linux")]
type ProtectedModel = crate::models::SealedSnapshot;
#[cfg(windows)]
type ProtectedModel = crate::models::WindowsSnapshot;

/// Protected native copies, each tied to its selected role.
#[cfg(any(target_os = "linux", windows))]
pub(crate) struct NativeModels {
    provider_833: Option<Arc<ProtectedModel>>,
    provider_1234: Option<Arc<ProtectedModel>>,
    base_encoder: Option<Arc<ProtectedModel>>,
}

#[cfg(any(target_os = "linux", windows))]
impl NativeModels {
    pub(crate) fn selected_833(&self) -> Option<&Arc<ProtectedModel>> {
        self.provider_833.as_ref()
    }
    pub(crate) fn selected_1234(&self) -> Option<&Arc<ProtectedModel>> {
        self.provider_1234.as_ref()
    }
    pub(crate) fn selected_encoder(&self) -> Option<&Arc<ProtectedModel>> {
        self.base_encoder.as_ref()
    }

    pub(crate) fn supports(&self, profile: crate::runtime::selected::SelectedModelProfile) -> bool {
        (!profile.provider_833() || self.provider_833.is_some())
            && (!profile.provider_1234() || self.provider_1234.is_some())
            && (!profile.base_encoder() || self.base_encoder.is_some())
    }

    fn exactly(&self, profile: crate::runtime::selected::SelectedModelProfile) -> bool {
        self.provider_833.is_some() == profile.provider_833()
            && self.provider_1234.is_some() == profile.provider_1234()
            && self.base_encoder.is_some() == profile.base_encoder()
    }

    // Existing full-bundle tests inspect every component through these helpers.
    #[cfg(test)]
    pub(crate) fn provider_833(&self) -> &Arc<ProtectedModel> {
        self.provider_833.as_ref().unwrap()
    }
    #[cfg(test)]
    pub(crate) fn provider_1234(&self) -> &Arc<ProtectedModel> {
        self.provider_1234.as_ref().unwrap()
    }
    #[cfg(test)]
    pub(crate) fn base_encoder(&self) -> &Arc<ProtectedModel> {
        self.base_encoder.as_ref().unwrap()
    }
}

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

/// A point-in-time observation from the exact retained transfer. It is not a
/// trust anchor, rights decision, current-status pointer or model admission.
#[allow(dead_code)] // consumed by a future independently authorized bridge
pub(crate) struct TransferObservation {
    pub(crate) binding: crate::runtime::selected::SelectedExecutionBinding,
    pub(crate) status_digest: crate::models::ModelDigest,
    pub(crate) status_revision: u64,
    pub(crate) grant_window: (u64, u64),
    pub(crate) status_window: (u64, u64),
    pub(crate) checked_at: u64,
}

/// Private ownership handoff; it cannot start or admit a model.
#[allow(dead_code)] // consumed by a future independently authorized bridge
pub(crate) struct RecheckedNativeTransfer {
    inner: Option<NativeBundleInner>,
    observation: Option<TransferObservation>,
    pid: u32,
}

impl Drop for RecheckedNativeTransfer {
    fn drop(&mut self) {
        if self.pid != std::process::id() {
            // Inherited resources may contain locks owned by vanished threads.
            if let Some(inner) = self.inner.take() {
                std::mem::forget(inner);
            }
            if let Some(observation) = self.observation.take() {
                std::mem::forget(observation);
            }
        }
    }
}

#[allow(dead_code)] // consumed by a future independently authorized bridge
impl RecheckedNativeTransfer {
    /// Origin identity only; does not establish a valid current observation.
    pub(crate) fn origin_pid(&self) -> u32 {
        self.pid
    }

    #[cfg(all(test, feature = "llama-cpp"))]
    pub(crate) fn simulate_foreign_origin(&mut self) {
        self.pid = 0;
    }

    pub(crate) fn recheck<'a>(
        &'a mut self,
        signed: &super::use_authority::SignedUseInputs<'_>,
    ) -> Result<&'a TransferObservation, RegistryError> {
        if self.pid != std::process::id() {
            return Err(RegistryError::Unavailable);
        }
        // A failed refresh must not leave the preceding observation usable.
        self.observation = None;
        let fresh = {
            let inner = self.inner.as_ref().ok_or(RegistryError::Unavailable)?;
            let checked = inner.slot.recheck(signed)?;
            let binding =
                crate::runtime::selected::SelectedExecutionBinding::from_observation(&checked);
            if !inner.binding.matches(&binding) {
                return Err(RegistryError::IntegrityMismatch);
            }
            TransferObservation {
                binding,
                status_digest: checked.status_digest(),
                status_revision: checked.status_revision(),
                grant_window: checked.grant_window(),
                status_window: checked.status_window(),
                checked_at: checked.checked_at(),
            }
        };
        self.observation = Some(fresh);
        self.observation.as_ref().ok_or(RegistryError::Unavailable)
    }

    /// An observation is unavailable after a failed recheck. It may still
    /// become stale immediately; this does not establish current authority.
    pub(crate) fn observation(&self) -> Result<&TransferObservation, RegistryError> {
        if self.pid != std::process::id() {
            return Err(RegistryError::Unavailable);
        }
        self.observation.as_ref().ok_or(RegistryError::Unavailable)
    }

    /// Borrow components only if the last recheck has not failed and the PID matches.
    /// Independent issuer, fresh clock and current status checks remain necessary.
    pub(crate) fn checked_inner(&self) -> Result<&NativeBundleInner, RegistryError> {
        self.observation()?;
        self.inner.as_ref().ok_or(RegistryError::Unavailable)
    }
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

    /// Recheck the exact candidate retained with this slot. Trust and current
    /// status remain the caller's independent responsibility.
    pub(crate) fn recheck<'a>(
        &'a self,
        signed: &super::use_authority::SignedUseInputs<'_>,
    ) -> Result<super::PreliminaryVerifiedUse<'a>, RegistryError> {
        if self.pid != std::process::id() {
            return Err(RegistryError::Unavailable);
        }
        self.candidate
            .as_ref()
            .ok_or(RegistryError::Unavailable)?
            .observe_verified_use(signed)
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
    /// Origin identity only; it is not an authority or freshness check.
    pub(crate) fn origin_pid(&self) -> u32 {
        self.pid
    }

    #[cfg(all(test, feature = "llama-cpp"))]
    pub(crate) fn simulate_foreign_origin(&mut self) {
        self.pid = 0;
    }

    /// Transfer the retained components internally without granting admission.
    /// The caller must retain the slot until every native model has stopped.
    #[cfg(test)]
    pub(crate) fn into_inner(mut self) -> Result<NativeBundleInner, RegistryError> {
        if self.pid != std::process::id() {
            return Err(RegistryError::Unavailable);
        }
        self.inner.take().ok_or(RegistryError::Unavailable)
    }

    /// Privately transfer only after a fresh check of the retained candidate.
    /// Caller-supplied trust inputs are not authenticated as an authority here.
    #[allow(dead_code)] // consumed by a future independently authorized bridge
    pub(crate) fn into_rechecked_transfer(
        mut self,
        signed: &super::use_authority::SignedUseInputs<'_>,
    ) -> Result<RecheckedNativeTransfer, RegistryError> {
        let observation = {
            let checked = self.recheck(signed)?;
            let binding =
                crate::runtime::selected::SelectedExecutionBinding::from_observation(&checked);
            let inner = self.inner.as_ref().ok_or(RegistryError::Unavailable)?;
            if !inner.binding.matches(&binding) {
                return Err(RegistryError::IntegrityMismatch);
            }
            TransferObservation {
                binding,
                status_digest: checked.status_digest(),
                status_revision: checked.status_revision(),
                grant_window: checked.grant_window(),
                status_window: checked.status_window(),
                checked_at: checked.checked_at(),
            }
        };
        let inner = self.inner.take().ok_or(RegistryError::Unavailable)?;
        Ok(RecheckedNativeTransfer {
            inner: Some(inner),
            observation: Some(observation),
            pid: self.pid,
        })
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
            .ok_or(RegistryError::Unavailable)?
            .slot
            .recheck(signed)
    }

    /// Prepare Linux sealed files from the exact retained candidate.
    #[cfg(target_os = "linux")]
    pub fn prepare(
        candidate: &Arc<super::PreliminaryLanguageBoundCandidate>,
        signed: &super::use_authority::SignedUseInputs<'_>,
    ) -> Result<Self, RegistryError> {
        Self::prepare_with_profile(
            candidate,
            signed,
            crate::runtime::selected::SelectedModelProfile::FULL,
        )
    }

    /// Seal only the requested roles already retained by the candidate.
    #[cfg(target_os = "linux")]
    pub fn prepare_with_profile(
        candidate: &Arc<super::PreliminaryLanguageBoundCandidate>,
        signed: &super::use_authority::SignedUseInputs<'_>,
        profile: crate::runtime::selected::SelectedModelProfile,
    ) -> Result<Self, RegistryError> {
        Self::prepare_inner(candidate, signed, |observation| {
            prepare_with_profile(observation, profile)
        })
    }

    /// Prepare Windows protected files in a trusted host-controlled directory.
    #[cfg(windows)]
    pub fn prepare(
        candidate: &Arc<super::PreliminaryLanguageBoundCandidate>,
        signed: &super::use_authority::SignedUseInputs<'_>,
        directory: &std::path::Path,
    ) -> Result<Self, RegistryError> {
        Self::prepare_with_profile(
            candidate,
            signed,
            directory,
            crate::runtime::selected::SelectedModelProfile::FULL,
        )
    }

    /// Stage only selected native roles in the host-controlled directory.
    #[cfg(windows)]
    pub fn prepare_with_profile(
        candidate: &Arc<super::PreliminaryLanguageBoundCandidate>,
        signed: &super::use_authority::SignedUseInputs<'_>,
        directory: &std::path::Path,
        profile: crate::runtime::selected::SelectedModelProfile,
    ) -> Result<Self, RegistryError> {
        Self::prepare_inner(candidate, signed, |observation| {
            prepare_with_profile(observation, directory, profile)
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

/// Each used component is obtained from the observation's retained snapshots.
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

fn parse(snapshot: &LanguageCandidate, language: &str) -> Result<Parsed, RegistryError> {
    if snapshot.language() != language {
        return Err(RegistryError::IntegrityMismatch);
    }
    let prompt = |role: Component, expected: String| {
        let part = snapshot.component(role).ok_or(RegistryError::Unavailable)?;
        EvaluatedPrompt::from_json(part.bytes(), &expected)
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
        let part = snapshot.component(role).ok_or(RegistryError::Unavailable)?;
        SecurityHead::from_safetensors(part.bytes(), &part.digest().to_hex())
            .map_err(|_| RegistryError::ValidationRejected)
    };
    let spam_head = head(Component::SpamHead)?;
    let phishing_head = head(Component::PhishingHead)?;
    let calibration = |role: Component, head: &SecurityHead, specialist| {
        let part = snapshot.component(role).ok_or(RegistryError::Unavailable)?;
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
    profile: crate::runtime::selected::SelectedModelProfile,
) -> Result<PreparedNative<'observation, 'candidate>, RegistryError> {
    let candidate = observation.candidate();
    if !models.exactly(profile)
        || models.selected_833().is_some_and(|model| {
            model.digest() != candidate.component_digest(Component::Provider833)
        })
        || models.selected_1234().is_some_and(|model| {
            model.digest() != candidate.component_digest(Component::Provider1234)
        })
        || models.selected_encoder().is_some_and(|model| {
            model.digest() != candidate.component_digest(Component::BaseEncoder)
        })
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

#[cfg(all(test, target_os = "linux"))]
pub(crate) fn prepare<'observation, 'candidate>(
    observation: &'observation PreliminaryVerifiedUse<'candidate>,
) -> Result<PreparedNative<'observation, 'candidate>, RegistryError> {
    prepare_with_profile(
        observation,
        crate::runtime::selected::SelectedModelProfile::FULL,
    )
}

#[cfg(target_os = "linux")]
fn prepare_with_profile<'observation, 'candidate>(
    observation: &'observation PreliminaryVerifiedUse<'candidate>,
    profile: crate::runtime::selected::SelectedModelProfile,
) -> Result<PreparedNative<'observation, 'candidate>, RegistryError> {
    let snapshot = &observation.candidate.candidate;
    if !snapshot.supports(profile) {
        return Err(RegistryError::Unavailable);
    }
    let parsed = parse(snapshot, observation.language())?;
    let models = NativeModels {
        provider_833: profile
            .provider_833()
            .then(|| {
                snapshot
                    .component(Component::Provider833)
                    .ok_or(RegistryError::Unavailable)?
                    .seal_for_native()
                    .map(Arc::new)
            })
            .transpose()?,
        provider_1234: profile
            .provider_1234()
            .then(|| {
                snapshot
                    .component(Component::Provider1234)
                    .ok_or(RegistryError::Unavailable)?
                    .seal_for_native()
                    .map(Arc::new)
            })
            .transpose()?,
        base_encoder: profile
            .base_encoder()
            .then(|| {
                snapshot
                    .component(Component::BaseEncoder)
                    .ok_or(RegistryError::Unavailable)?
                    .seal_for_native()
                    .map(Arc::new)
            })
            .transpose()?,
    };
    finish(observation, models, parsed, profile)
}

#[cfg(all(test, windows))]
pub(crate) fn prepare<'observation, 'candidate>(
    observation: &'observation PreliminaryVerifiedUse<'candidate>,
    directory: &std::path::Path,
) -> Result<PreparedNative<'observation, 'candidate>, RegistryError> {
    prepare_with_profile(
        observation,
        directory,
        crate::runtime::selected::SelectedModelProfile::FULL,
    )
}

#[cfg(windows)]
fn prepare_with_profile<'observation, 'candidate>(
    observation: &'observation PreliminaryVerifiedUse<'candidate>,
    directory: &std::path::Path,
    profile: crate::runtime::selected::SelectedModelProfile,
) -> Result<PreparedNative<'observation, 'candidate>, RegistryError> {
    let snapshot = &observation.candidate.candidate;
    if !snapshot.supports(profile) {
        return Err(RegistryError::Unavailable);
    }
    let parsed = parse(snapshot, observation.language())?;
    let models = NativeModels {
        provider_833: profile
            .provider_833()
            .then(|| {
                snapshot
                    .component(Component::Provider833)
                    .ok_or(RegistryError::Unavailable)?
                    .windows_for_native(directory)
                    .map(Arc::new)
            })
            .transpose()?,
        provider_1234: profile
            .provider_1234()
            .then(|| {
                snapshot
                    .component(Component::Provider1234)
                    .ok_or(RegistryError::Unavailable)?
                    .windows_for_native(directory)
                    .map(Arc::new)
            })
            .transpose()?,
        base_encoder: profile
            .base_encoder()
            .then(|| {
                snapshot
                    .component(Component::BaseEncoder)
                    .ok_or(RegistryError::Unavailable)?
                    .windows_for_native(directory)
                    .map(Arc::new)
            })
            .transpose()?,
    };
    finish(observation, models, parsed, profile)
}
