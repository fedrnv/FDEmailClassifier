// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
//! Preliminary preparation of the retained 833 topic model and its paired prompt.

use super::use_authority::SignedUseInputs;
use super::{EvaluatedPrompt, ModelDigest, RegistryError, SelectedRegistry, Snapshot};
use serde::Deserialize;
use sha2::{Digest, Sha256};
use std::sync::Arc;

const SCHEMA: &str = "fdec-topics-only-package/v1";
const PROVIDER: &str = "833_step650";
const MODEL_PATH: &str = "providers/833_step650/classifier-f16.gguf";
const PROMPT_PATH: &str = "runtime-contract.json";
const MAX_MANIFEST_BYTES: usize = 4096;
const MAX_PROMPT_FILE_BYTES: u64 = 16 * 1024;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct TopicsManifest {
    schema: String,
    provider: String,
    language: String,
    model: Payload,
    evaluated_prompt: Payload,
    prompt_canonical_sha256: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Payload {
    path: String,
    sha256: String,
    size: u64,
}

/// Immutable, checked model and prompt snapshots for one exact topics package.
///
/// The caller supplies the issuer key, current status identity and revision
/// floor, clock, and installation. Preparation records a preliminary check
/// against those inputs. A trusted host must independently establish them and
/// recheck current authority before runtime use and result publication.
pub struct PreliminaryTopicsCandidate {
    model: Arc<Snapshot>,
    prompt: Arc<Snapshot>,
    evaluated_prompt: Arc<EvaluatedPrompt>,
    authority: TopicsUseBinding,
}

impl PreliminaryTopicsCandidate {
    /// Validate the closed topics manifest and signed use documents before
    /// opening its two content-addressed cache entries. The configured
    /// registry root and its parent directories are part of the caller's
    /// trust boundary. Manifest paths are fixed logical role identifiers.
    ///
    /// Schema `fdec-topics-only-package/v1` has `provider` set to `833_step650`,
    /// a `language`, `prompt_canonical_sha256`, and exactly two payload records.
    /// Each record contains `path`, `sha256` and `size` for the original bytes.
    /// The `model` path is `providers/833_step650/classifier-f16.gguf` and the
    /// `evaluated_prompt` path is `runtime-contract.json`.
    ///
    /// The v2 grant must have purpose `fdfiles-private-topic-classification/v1`
    /// and include the manifest language. Its `manifest_sha256` binds the exact
    /// JSON bytes, and its `description_sha256` binds the canonical evaluated
    /// prompt digest.
    pub fn prepare(
        registry: &SelectedRegistry,
        manifest_bytes: &[u8],
        signed: &SignedUseInputs<'_>,
    ) -> Result<Self, RegistryError> {
        if manifest_bytes.len() > MAX_MANIFEST_BYTES {
            return Err(RegistryError::TooLarge);
        }
        let manifest_digest = ModelDigest(Sha256::digest(manifest_bytes).into());
        if manifest_digest != signed.context.manifest_digest {
            return Err(RegistryError::IntegrityMismatch);
        }
        let manifest: TopicsManifest = serde_json::from_slice(manifest_bytes)
            .map_err(|_| RegistryError::ValidationRejected)?;
        if manifest.schema != SCHEMA
            || manifest.provider != PROVIDER
            || manifest.model.path != MODEL_PATH
            || manifest.evaluated_prompt.path != PROMPT_PATH
            || manifest.model.size == 0
            || manifest.evaluated_prompt.size == 0
            || manifest.evaluated_prompt.size > MAX_PROMPT_FILE_BYTES
        {
            return Err(RegistryError::ValidationRejected);
        }
        let model_digest = ModelDigest::parse(&manifest.model.sha256)?;
        let prompt_digest = ModelDigest::parse(&manifest.evaluated_prompt.sha256)?;
        let prompt_canonical_digest = ModelDigest::parse(&manifest.prompt_canonical_sha256)?;
        if prompt_canonical_digest != signed.context.description_digest {
            return Err(RegistryError::IntegrityMismatch);
        }
        let authority = TopicsUseBinding::verify(
            manifest.language,
            manifest_digest,
            prompt_canonical_digest,
            signed,
        )?;

        let prompt = registry
            .cache
            .prepare_with_storage_and_size(
                prompt_digest,
                "json",
                false,
                Some(manifest.evaluated_prompt.size),
            )?
            .snapshot;
        let evaluated_prompt =
            EvaluatedPrompt::from_json(prompt.bytes(), &manifest.prompt_canonical_sha256)
                .map_err(|_| RegistryError::ValidationRejected)?;
        let model = registry
            .cache
            .prepare_with_storage_and_size(
                model_digest,
                "gguf",
                registry.shared_model_snapshots,
                Some(manifest.model.size),
            )?
            .snapshot;
        if !model.bytes().starts_with(b"GGUF") {
            return Err(RegistryError::ValidationRejected);
        }

        Ok(Self {
            model,
            prompt,
            evaluated_prompt: Arc::new(evaluated_prompt),
            authority,
        })
    }

    /// Verify the original grant against a new independently supplied status
    /// and check time. The two retained payloads stay bound to the same scope.
    pub fn recheck(&self, signed: &SignedUseInputs<'_>) -> Result<(), RegistryError> {
        self.authority.recheck(signed)
    }

    pub fn provider(&self) -> &'static str {
        PROVIDER
    }

    pub fn language(&self) -> &str {
        &self.authority.language
    }

    pub fn manifest_digest(&self) -> ModelDigest {
        self.authority.manifest_digest
    }

    pub fn prompt_canonical_digest(&self) -> ModelDigest {
        self.authority.description_digest
    }

    pub fn model(&self) -> &Snapshot {
        &self.model
    }

    pub fn prompt(&self) -> &Snapshot {
        &self.prompt
    }

    #[cfg(any(target_os = "linux", windows))]
    pub(crate) fn evaluated_prompt_arc(&self) -> Arc<EvaluatedPrompt> {
        Arc::clone(&self.evaluated_prompt)
    }

    pub fn evaluated_prompt(&self) -> &EvaluatedPrompt {
        &self.evaluated_prompt
    }
}

pub(super) struct TopicsUseBinding {
    language: String,
    manifest_digest: ModelDigest,
    description_digest: ModelDigest,
    issuer_public_key: [u8; 32],
    installation_digest: ModelDigest,
    grant_digest: ModelDigest,
    prepared_status: ModelDigest,
    prepared_revision: u64,
    prepared_at: u64,
}

impl TopicsUseBinding {
    pub(super) fn verify(
        language: String,
        manifest_digest: ModelDigest,
        description_digest: ModelDigest,
        signed: &SignedUseInputs<'_>,
    ) -> Result<Self, RegistryError> {
        if manifest_digest != signed.context.manifest_digest
            || description_digest != signed.context.description_digest
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        let verified_use = signed.verified_topics_details(&language)?;
        Ok(Self {
            language,
            manifest_digest,
            description_digest,
            issuer_public_key: *signed.issuer_public_key,
            installation_digest: signed.context.installation_digest,
            grant_digest: verified_use.grant_digest,
            prepared_status: verified_use.status_digest,
            prepared_revision: verified_use.status_revision,
            prepared_at: verified_use.checked_at,
        })
    }

    pub(super) fn recheck(&self, signed: &SignedUseInputs<'_>) -> Result<(), RegistryError> {
        if signed.context.manifest_digest != self.manifest_digest
            || signed.context.description_digest != self.description_digest
            || signed.context.installation_digest != self.installation_digest
            || signed.issuer_public_key != &self.issuer_public_key
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        let use_details = signed.verified_topics_details(&self.language)?;
        if use_details.grant_digest != self.grant_digest
            || use_details.checked_at < self.prepared_at
            || use_details.status_revision < self.prepared_revision
            || (use_details.status_revision == self.prepared_revision
                && use_details.status_digest != self.prepared_status)
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        Ok(())
    }
}

#[cfg(all(test, any(target_os = "linux", windows)))]
mod tests;
