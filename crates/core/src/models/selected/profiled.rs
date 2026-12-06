//! A partial candidate owns only selected model snapshots, never an admission.
use super::*;
use crate::runtime::selected::SelectedModelProfile;

pub(super) struct ProfiledSelectedSnapshot {
    models: [Option<Arc<Snapshot>>; 3],
    metadata: [Arc<Snapshot>; 6],
    identities: [ModelDigest; 9],
    prompt_833_canonical: ModelDigest,
    prompt_1234_canonical: ModelDigest,
    language: String,
}

impl ProfiledSelectedSnapshot {
    pub(super) fn component(&self, component: Component) -> Option<&Snapshot> {
        let index = component.index();
        if index < 3 {
            self.models[index].as_deref()
        } else {
            Some(self.metadata[index - 3].as_ref())
        }
    }

    pub(super) fn component_digest(&self, component: Component) -> ModelDigest {
        self.identities[component.index()]
    }

    pub(super) fn supports(&self, profile: SelectedModelProfile) -> bool {
        (!profile.provider_833() || self.models[0].is_some())
            && (!profile.provider_1234() || self.models[1].is_some())
            && (!profile.base_encoder() || self.models[2].is_some())
    }

    pub(super) fn prompt_833_canonical(&self) -> ModelDigest {
        self.prompt_833_canonical
    }

    pub(super) fn prompt_1234_canonical(&self) -> ModelDigest {
        self.prompt_1234_canonical
    }

    pub(super) fn language(&self) -> &str {
        &self.language
    }
}

impl SelectedRegistry {
    pub(super) fn prepare_profiled_verified(
        &self,
        ids: &SelectedIdentities,
        description: &[u8],
        expected_description: ModelDigest,
        sizes: [u64; 9],
        profile: SelectedModelProfile,
    ) -> Result<ProfiledSelectedSnapshot, RegistryError> {
        self.prepare_with_model_mask(
            ids,
            description,
            expected_description,
            sizes,
            [
                profile.provider_833(),
                profile.provider_1234(),
                profile.base_encoder(),
            ],
        )
    }

    // Internal derivative preparation checks the original files without holding
    // an F16 model lease. This does not construct an empty runtime profile.
    pub(super) fn prepare_with_model_mask(
        &self,
        ids: &SelectedIdentities,
        description: &[u8],
        expected_description: ModelDigest,
        sizes: [u64; 9],
        requested: [bool; 3],
    ) -> Result<ProfiledSelectedSnapshot, RegistryError> {
        ids.verify_selection(description, expected_description)?;
        let identities = [
            ids.provider_833,
            ids.provider_1234,
            ids.base_encoder,
            ids.prompt_833,
            ids.prompt_1234,
            ids.spam_head,
            ids.phishing_head,
            ids.spam_calibration,
            ids.phishing_calibration,
        ];
        let mut models: [Option<Arc<Snapshot>>; 3] = [None, None, None];
        for index in 0..3 {
            if requested[index] {
                let part = self
                    .cache
                    .prepare_with_storage(identities[index], "gguf", self.shared_model_snapshots)?
                    .snapshot;
                if u64::try_from(part.bytes().len()).ok() != Some(sizes[index]) {
                    return Err(RegistryError::ValidationRejected);
                }
                models[index] = Some(part);
            } else {
                // This checks the source at preparation only. No handle or bytes
                // of the omitted model survive into the returned candidate.
                self.cache
                    .verify_unretained_model(identities[index], sizes[index])?;
            }
        }
        let extensions = ["json", "json", "safetensors", "safetensors", "json", "json"];
        let mut metadata = Vec::with_capacity(6);
        for (index, extension) in extensions.into_iter().enumerate() {
            let part = self
                .cache
                .prepare_with_storage(identities[index + 3], extension, false)?
                .snapshot;
            if u64::try_from(part.bytes().len()).ok() != Some(sizes[index + 3]) {
                return Err(RegistryError::ValidationRejected);
            }
            metadata.push(part);
        }
        let metadata: [Arc<Snapshot>; 6] = metadata
            .try_into()
            .map_err(|_| RegistryError::InvalidConfiguration)?;
        validate_metadata(&metadata, ids)?;
        Ok(ProfiledSelectedSnapshot {
            models,
            metadata,
            identities,
            prompt_833_canonical: ids.prompt_833_canonical,
            prompt_1234_canonical: ids.prompt_1234_canonical,
            language: ids.language.clone(),
        })
    }
}
