//! Internal synthetic-only assembly from one retained observation.
//!
//! It does not authenticate the caller's trust inputs, establish rights or
//! produce an admitted model. A signed observation can become stale at once.

use super::{Component, PreliminaryVerifiedUse, RegistryError, SelectedSnapshot};
use crate::classifier::{
    EvaluatedPrompt,
    security::{SecurityCalibration, SecurityHead, Specialist},
};
use std::sync::Arc;

#[cfg(target_os = "linux")]
type NativeModels = super::LinuxSelectedSnapshot;
#[cfg(windows)]
type NativeModels = super::WindowsSelectedSnapshot;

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
