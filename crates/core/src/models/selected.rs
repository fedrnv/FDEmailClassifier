// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
//! Atomic integrity snapshots for the selected multi-file classifier.
//! This registry does not establish authority or issue inference admission.

use super::*;
use crate::classifier::{
    EvaluatedPrompt,
    security::{SecurityCalibration, SecurityHead, Specialist},
};
use serde::Deserialize;

#[cfg(any(target_os = "linux", windows))]
pub mod compact_topics;
pub mod manifest;
mod profiled;
pub mod topics;
pub mod use_authority;

/// Independently supplied file identities and canonical descriptor identities.
/// Supplying these hashes does not authenticate their provenance.
pub struct SelectedIdentities {
    pub provider_833: ModelDigest,
    pub provider_1234: ModelDigest,
    pub base_encoder: ModelDigest,
    pub prompt_833: ModelDigest,
    pub prompt_1234: ModelDigest,
    pub prompt_833_canonical: ModelDigest,
    pub prompt_1234_canonical: ModelDigest,
    pub spam_head: ModelDigest,
    pub phishing_head: ModelDigest,
    pub spam_calibration: ModelDigest,
    pub phishing_calibration: ModelDigest,
    pub language: String,
}

#[derive(Deserialize)]
struct FrozenSelection {
    schema: String,
    selection_role: String,
    test_inferred_rows: u64,
    security_encoder_input: String,
    general: GeneralSelection,
    general_providers: GeneralProviders,
    security: SecuritySelection,
}
#[derive(Deserialize)]
struct GeneralSelection {
    data_role: String,
    provisional: bool,
    allow_fallback: bool,
    route: GeneralRoute,
}
#[derive(Deserialize)]
struct GeneralRoute {
    topics: String,
    priority: String,
    suggested_action: String,
}
#[derive(Deserialize)]
struct GeneralProviders {
    #[serde(rename = "833_step650")]
    provider_833: ProviderIdentity,
    #[serde(rename = "1234_step960")]
    provider_1234: ProviderIdentity,
}
#[derive(Deserialize)]
struct ProviderIdentity {
    provider: String,
    inference_contract_sha256: String,
    test_inferred_rows: u64,
}
#[derive(Deserialize)]
struct SecuritySelection {
    spam: SecurityIdentity,
    phishing: SecurityIdentity,
}
#[derive(Deserialize)]
struct SecurityIdentity {
    head: String,
    weights_sha256: String,
    calibration_sha256: String,
}

impl SelectedIdentities {
    /// Check the selected producer description against these component hashes.
    /// The caller must independently authenticate `expected` and bind the GGUF
    /// file hashes: this description does not identify those file bytes.
    /// Fallback is deliberately not implemented by this verification.
    pub fn verify_selection(
        &self,
        bytes: &[u8],
        expected: ModelDigest,
    ) -> Result<(), RegistryError> {
        if bytes.len() > 64 * 1024 {
            return Err(RegistryError::ValidationRejected);
        }
        let actual: [u8; 32] = Sha256::digest(bytes).into();
        if actual != expected.0 {
            return Err(RegistryError::IntegrityMismatch);
        }
        let selected: FrozenSelection =
            serde_json::from_slice(bytes).map_err(|_| RegistryError::ValidationRejected)?;
        let general = &selected.general;
        let providers = &selected.general_providers;
        let security = &selected.security;
        if selected.schema != "fdec-frozen-selected-classifier/v1"
            || selected.selection_role != "validation"
            || selected.test_inferred_rows != 0
            || selected.security_encoder_input != "canonical-subject-body-2048-tokens-or-abstain/v1"
            || general.data_role != "validation"
            || general.provisional
            || !general.allow_fallback
            || general.route.topics != "833_step650"
            || general.route.priority != "1234_step960"
            || general.route.suggested_action != "1234_step960"
            || providers.provider_833.provider != "833_step650"
            || providers.provider_1234.provider != "1234_step960"
            || providers.provider_833.test_inferred_rows != 0
            || providers.provider_1234.test_inferred_rows != 0
            || providers.provider_833.inference_contract_sha256
                != self.prompt_833_canonical.to_hex()
            || providers.provider_1234.inference_contract_sha256
                != self.prompt_1234_canonical.to_hex()
            || security.spam.head != "spam"
            || security.phishing.head != "phishing"
            || security.spam.weights_sha256 != self.spam_head.to_hex()
            || security.phishing.weights_sha256 != self.phishing_head.to_hex()
            || security.spam.calibration_sha256 != self.spam_calibration.to_hex()
            || security.phishing.calibration_sha256 != self.phishing_calibration.to_hex()
        {
            return Err(RegistryError::ValidationRejected);
        }
        Ok(())
    }
}

#[derive(Clone, Copy)]
pub enum Component {
    Provider833,
    Provider1234,
    BaseEncoder,
    Prompt833,
    Prompt1234,
    SpamHead,
    PhishingHead,
    SpamCalibration,
    PhishingCalibration,
}
impl Component {
    fn index(self) -> usize {
        match self {
            Self::Provider833 => 0,
            Self::Provider1234 => 1,
            Self::BaseEncoder => 2,
            Self::Prompt833 => 3,
            Self::Prompt1234 => 4,
            Self::SpamHead => 5,
            Self::PhishingHead => 6,
            Self::SpamCalibration => 7,
            Self::PhishingCalibration => 8,
        }
    }
}

/// Stable immutable bytes; this value is not an admitted classifier.
pub struct SelectedSnapshot {
    parts: [Arc<Snapshot>; 9],
    prompt_833_canonical: ModelDigest,
    prompt_1234_canonical: ModelDigest,
    language: String,
}
impl SelectedSnapshot {
    pub fn component(&self, role: Component) -> &Snapshot {
        &self.parts[role.index()]
    }
    pub fn prompt_833_canonical(&self) -> ModelDigest {
        self.prompt_833_canonical
    }
    pub fn prompt_1234_canonical(&self) -> ModelDigest {
        self.prompt_1234_canonical
    }
    pub fn language(&self) -> &str {
        &self.language
    }

    /// Seal all three Linux model files, releasing partial copies on failure.
    /// Their retained leases share this registry's budget. This is not admission.
    #[cfg(target_os = "linux")]
    pub fn seal_for_native(&self) -> Result<LinuxSelectedSnapshot, RegistryError> {
        Ok(LinuxSelectedSnapshot {
            provider_833: Arc::new(self.component(Component::Provider833).seal_for_native()?),
            provider_1234: Arc::new(self.component(Component::Provider1234).seal_for_native()?),
            base_encoder: Arc::new(self.component(Component::BaseEncoder).seal_for_native()?),
        })
    }

    /// Stage all three model files together, or release every staged file on
    /// failure. The returned handles retain their shared budget reservations.
    /// This does not authenticate the bundle or admit it for inference.
    #[cfg(windows)]
    pub fn windows_for_native(
        &self,
        directory: &Path,
    ) -> Result<WindowsSelectedSnapshot, RegistryError> {
        Ok(WindowsSelectedSnapshot {
            provider_833: Arc::new(
                self.component(Component::Provider833)
                    .windows_for_native(directory)?,
            ),
            provider_1234: Arc::new(
                self.component(Component::Provider1234)
                    .windows_for_native(directory)?,
            ),
            base_encoder: Arc::new(
                self.component(Component::BaseEncoder)
                    .windows_for_native(directory)?,
            ),
        })
    }
}

/// Three sealed files from one selected snapshot. This is not admission.
#[cfg(target_os = "linux")]
pub struct LinuxSelectedSnapshot {
    provider_833: Arc<SealedSnapshot>,
    provider_1234: Arc<SealedSnapshot>,
    base_encoder: Arc<SealedSnapshot>,
}

#[cfg(target_os = "linux")]
impl LinuxSelectedSnapshot {
    pub fn provider_833(&self) -> &Arc<SealedSnapshot> {
        &self.provider_833
    }
    pub fn provider_1234(&self) -> &Arc<SealedSnapshot> {
        &self.provider_1234
    }
    pub fn base_encoder(&self) -> &Arc<SealedSnapshot> {
        &self.base_encoder
    }
}

/// Three protected handles from one selected snapshot. This is not admission.
#[cfg(windows)]
pub struct WindowsSelectedSnapshot {
    provider_833: Arc<WindowsSnapshot>,
    provider_1234: Arc<WindowsSnapshot>,
    base_encoder: Arc<WindowsSnapshot>,
}

#[cfg(windows)]
impl WindowsSelectedSnapshot {
    pub fn provider_833(&self) -> &Arc<WindowsSnapshot> {
        &self.provider_833
    }
    pub fn provider_1234(&self) -> &Arc<WindowsSnapshot> {
        &self.provider_1234
    }
    pub fn base_encoder(&self) -> &Arc<WindowsSnapshot> {
        &self.base_encoder
    }
}

/// Bound to the registry that prepared every component.
pub struct SelectedCandidate {
    origin: Arc<()>,
    bundle: Arc<SelectedSnapshot>,
}
#[derive(Clone)]
pub struct SelectedView {
    revision: u64,
    bundle: Option<Arc<SelectedSnapshot>>,
}
impl SelectedView {
    pub fn revision(&self) -> u64 {
        self.revision
    }
    pub fn bundle(&self) -> Option<&SelectedSnapshot> {
        self.bundle.as_deref()
    }
}
#[derive(Default)]
struct State {
    revision: u64,
    active: Option<Arc<SelectedSnapshot>>,
    previous: Option<Arc<SelectedSnapshot>>,
}

/// One atomic selection over the underlying registry's shared snapshot budget.
pub struct SelectedRegistry {
    cache: Registry,
    state: Mutex<State>,
    shared_model_snapshots: bool,
}
impl SelectedRegistry {
    pub fn with_budget(
        cache_dir: &Path,
        max_file_bytes: usize,
        total_bytes: usize,
    ) -> Result<Self, RegistryError> {
        Ok(Self {
            cache: Registry::with_budget(cache_dir, max_file_bytes, total_bytes)?,
            state: Mutex::new(State::default()),
            shared_model_snapshots: false,
        })
    }

    /// Opt in to one sealed file shared by candidate and native model on
    /// 64-bit Linux. No source file or unsealed mapping is trusted as immutable.
    pub fn with_shared_linux_model_snapshots(
        cache_dir: &Path,
        max_file_bytes: usize,
        total_bytes: usize,
    ) -> Result<Self, RegistryError> {
        #[cfg(not(all(target_os = "linux", target_pointer_width = "64")))]
        {
            let _ = (cache_dir, max_file_bytes, total_bytes);
            Err(RegistryError::UnsupportedPlatform)
        }
        #[cfg(all(target_os = "linux", target_pointer_width = "64"))]
        {
            let mut registry = Self::with_budget(cache_dir, max_file_bytes, total_bytes)?;
            registry.shared_model_snapshots = true;
            Ok(registry)
        }
    }
    pub fn budget_status(&self) -> Result<BudgetStatus, RegistryError> {
        self.cache.budget_status()
    }
    pub fn view(&self) -> Result<SelectedView, RegistryError> {
        let state = self
            .state
            .lock()
            .map_err(|_| RegistryError::StateUnavailable)?;
        Ok(SelectedView {
            revision: state.revision,
            bundle: state.active.clone(),
        })
    }

    /// Also validate the producer's selected-route description before reading
    /// local artifacts. This still does not authenticate the supplied digest,
    /// bind GGUF bytes to producer provenance, or grant inference authority.
    pub fn prepare_verified(
        &self,
        ids: &SelectedIdentities,
        selected_description: &[u8],
        expected_description: ModelDigest,
    ) -> Result<SelectedCandidate, RegistryError> {
        ids.verify_selection(selected_description, expected_description)?;
        self.prepare(ids)
    }

    /// Read all nine files and validate their bounded formats and relationships.
    /// File names are `<digest>.gguf`, `<digest>.json` and `<digest>.safetensors`.
    /// The expected identities must come from an independently trusted source.
    pub fn prepare(&self, ids: &SelectedIdentities) -> Result<SelectedCandidate, RegistryError> {
        let files = [
            (ids.provider_833, "gguf"),
            (ids.provider_1234, "gguf"),
            (ids.base_encoder, "gguf"),
            (ids.prompt_833, "json"),
            (ids.prompt_1234, "json"),
            (ids.spam_head, "safetensors"),
            (ids.phishing_head, "safetensors"),
            (ids.spam_calibration, "json"),
            (ids.phishing_calibration, "json"),
        ];
        let parts: Vec<_> = files
            .into_iter()
            .map(|(digest, extension)| {
                self.cache
                    .prepare_with_storage(
                        digest,
                        extension,
                        self.shared_model_snapshots && extension == "gguf",
                    )
                    .map(|candidate| candidate.snapshot)
            })
            .collect::<Result<_, _>>()?;
        let parts: [Arc<Snapshot>; 9] = parts
            .try_into()
            .map_err(|_| RegistryError::InvalidConfiguration)?;
        validate_metadata(&parts[3..], ids)?;
        Ok(SelectedCandidate {
            origin: Arc::clone(&self.cache.origin),
            bundle: Arc::new(SelectedSnapshot {
                parts,
                prompt_833_canonical: ids.prompt_833_canonical,
                prompt_1234_canonical: ids.prompt_1234_canonical,
                language: ids.language.clone(),
            }),
        })
    }

    /// Atomic selection only; a permissive callback is not model admission.
    pub fn activate<F>(
        &self,
        candidate: SelectedCandidate,
        expected_revision: u64,
        validate: F,
    ) -> Result<u64, RegistryError>
    where
        F: FnOnce(&SelectedSnapshot) -> bool,
    {
        if !Arc::ptr_eq(&candidate.origin, &self.cache.origin) {
            return Err(RegistryError::WrongRegistry);
        }
        {
            let state = self
                .state
                .lock()
                .map_err(|_| RegistryError::StateUnavailable)?;
            if state.revision != expected_revision {
                return Err(RegistryError::Conflict);
            }
        }
        if !validate(&candidate.bundle) {
            return Err(RegistryError::ValidationRejected);
        }
        let mut state = self
            .state
            .lock()
            .map_err(|_| RegistryError::StateUnavailable)?;
        if state.revision != expected_revision {
            return Err(RegistryError::Conflict);
        }
        let revision = state
            .revision
            .checked_add(1)
            .ok_or(RegistryError::RevisionExhausted)?;
        state.previous = state.active.replace(candidate.bundle);
        state.revision = revision;
        Ok(revision)
    }
    pub fn rollback(&self, expected_revision: u64) -> Result<u64, RegistryError> {
        let mut state = self
            .state
            .lock()
            .map_err(|_| RegistryError::StateUnavailable)?;
        if state.revision != expected_revision {
            return Err(RegistryError::Conflict);
        }
        if state.previous.is_none() {
            return Err(RegistryError::NoPrevious);
        }
        let revision = state
            .revision
            .checked_add(1)
            .ok_or(RegistryError::RevisionExhausted)?;
        let previous = state.previous.take().expect("previous bundle checked");
        state.previous = state.active.replace(previous);
        state.revision = revision;
        Ok(revision)
    }
}

fn validate_metadata(
    parts: &[Arc<Snapshot>],
    ids: &SelectedIdentities,
) -> Result<(), RegistryError> {
    if parts.len() != 6 {
        return Err(RegistryError::InvalidConfiguration);
    }
    EvaluatedPrompt::from_json(parts[0].bytes(), &ids.prompt_833_canonical.to_hex())
        .map_err(|_| RegistryError::ValidationRejected)?;
    EvaluatedPrompt::from_json(parts[1].bytes(), &ids.prompt_1234_canonical.to_hex())
        .map_err(|_| RegistryError::ValidationRejected)?;
    let spam = SecurityHead::from_safetensors(parts[2].bytes(), &ids.spam_head.to_hex())
        .map_err(|_| RegistryError::ValidationRejected)?;
    let phishing = SecurityHead::from_safetensors(parts[3].bytes(), &ids.phishing_head.to_hex())
        .map_err(|_| RegistryError::ValidationRejected)?;
    SecurityCalibration::from_json(
        parts[4].bytes(),
        &ids.spam_calibration.to_hex(),
        &spam,
        Specialist::Spam,
        &ids.language,
    )
    .map_err(|_| RegistryError::ValidationRejected)?;
    SecurityCalibration::from_json(
        parts[5].bytes(),
        &ids.phishing_calibration.to_hex(),
        &phishing,
        Specialist::Phishing,
        &ids.language,
    )
    .map_err(|_| RegistryError::ValidationRejected)?;
    Ok(())
}

#[cfg(test)]
mod tests;
