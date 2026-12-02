// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
//! Atomic integrity snapshots for the selected multi-file classifier.
//! This registry does not establish authority or issue inference admission.

use super::*;
use crate::classifier::{
    EvaluatedPrompt,
    security::{SecurityCalibration, SecurityHead, Specialist},
};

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
        })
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
                    .prepare_with_extension(digest, extension)
                    .map(|candidate| candidate.snapshot)
            })
            .collect::<Result<_, _>>()?;
        let parts: [Arc<Snapshot>; 9] = parts
            .try_into()
            .map_err(|_| RegistryError::InvalidConfiguration)?;
        EvaluatedPrompt::from_json(parts[3].bytes(), &ids.prompt_833_canonical.to_hex())
            .map_err(|_| RegistryError::ValidationRejected)?;
        EvaluatedPrompt::from_json(parts[4].bytes(), &ids.prompt_1234_canonical.to_hex())
            .map_err(|_| RegistryError::ValidationRejected)?;
        let spam = SecurityHead::from_safetensors(parts[5].bytes(), &ids.spam_head.to_hex())
            .map_err(|_| RegistryError::ValidationRejected)?;
        let phishing =
            SecurityHead::from_safetensors(parts[6].bytes(), &ids.phishing_head.to_hex())
                .map_err(|_| RegistryError::ValidationRejected)?;
        SecurityCalibration::from_json(
            parts[7].bytes(),
            &ids.spam_calibration.to_hex(),
            &spam,
            Specialist::Spam,
            &ids.language,
        )
        .map_err(|_| RegistryError::ValidationRejected)?;
        SecurityCalibration::from_json(
            parts[8].bytes(),
            &ids.phishing_calibration.to_hex(),
            &phishing,
            Specialist::Phishing,
            &ids.language,
        )
        .map_err(|_| RegistryError::ValidationRejected)?;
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

#[cfg(test)]
mod tests;
