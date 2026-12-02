// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
//! Derive selected artifact identities from an independently identified manifest.
//! Digest matching here is not HMAC verification, licensing or inference admission.

use super::*;
use std::collections::BTreeMap;

const MAX_MANIFEST_BYTES: usize = 1024 * 1024;
const MAX_FILES: usize = 512;
const PATHS: [&str; 9] = [
    "providers/833_step650/classifier-f16.gguf",
    "providers/1234_step960/classifier-f16.gguf",
    "base/base-f16.gguf",
    "runtime-contract.json",
    "runtime-contract.json",
    "security/spam/model.safetensors",
    "security/phishing/model.safetensors",
    "security/spam/calibration.json",
    "security/phishing/calibration.json",
];

#[derive(Deserialize)]
struct Manifest {
    schema: String,
    files: Vec<FileRecord>,
    hmac_sha256: String,
    #[serde(rename = "public_weight_redistribution_approved")]
    _public_weight_redistribution_approved: bool,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct FileRecord {
    path: String,
    sha256: String,
    size: u64,
}

/// A checked identity mapping, not a model-use authorization or HMAC result.
pub struct ManifestSelection {
    identities: SelectedIdentities,
    sizes: [u64; 9],
    description_digest: ModelDigest,
}
impl ManifestSelection {
    /// Validate exact manifest bytes against an independently trusted digest,
    /// then bind its named files to the selected classifier description.
    /// The caller separately verifies the manifest signature and current rights.
    pub fn from_manifest(
        manifest_bytes: &[u8],
        expected_manifest: ModelDigest,
        description_bytes: &[u8],
        language: &str,
    ) -> Result<Self, RegistryError> {
        if manifest_bytes.len() > MAX_MANIFEST_BYTES || description_bytes.len() > 64 * 1024 {
            return Err(RegistryError::ValidationRejected);
        }
        let actual: [u8; 32] = Sha256::digest(manifest_bytes).into();
        if actual != expected_manifest.0 {
            return Err(RegistryError::IntegrityMismatch);
        }
        let manifest: Manifest = serde_json::from_slice(manifest_bytes)
            .map_err(|_| RegistryError::ValidationRejected)?;
        if manifest.schema != "fdec-model-candidate/v1"
            || manifest.files.is_empty()
            || manifest.files.len() > MAX_FILES
            || ModelDigest::parse(&manifest.hmac_sha256).is_err()
        {
            return Err(RegistryError::ValidationRejected);
        }

        let mut files = BTreeMap::new();
        for file in &manifest.files {
            let safe = !file.path.is_empty()
                && file.path.len() <= 512
                && !file
                    .path
                    .bytes()
                    .any(|b| b.is_ascii_control() || matches!(b, b'\\' | b':'))
                && file
                    .path
                    .split('/')
                    .all(|part| !part.is_empty() && part != "." && part != "..");
            if !safe
                || file.size == 0
                || ModelDigest::parse(&file.sha256).is_err()
                || files.insert(file.path.as_str(), file).is_some()
            {
                return Err(RegistryError::ValidationRejected);
            }
        }
        let lookup = |name| -> Result<(ModelDigest, u64), RegistryError> {
            let record = files.get(name).ok_or(RegistryError::ValidationRejected)?;
            Ok((
                ModelDigest::parse(&record.sha256)
                    .map_err(|_| RegistryError::ValidationRejected)?,
                record.size,
            ))
        };
        let (description_digest, description_size) = lookup("classifier.json")?;
        if u64::try_from(description_bytes.len()).ok() != Some(description_size) {
            return Err(RegistryError::ValidationRejected);
        }
        let actual_description: [u8; 32] = Sha256::digest(description_bytes).into();
        if actual_description != description_digest.0 {
            return Err(RegistryError::IntegrityMismatch);
        }
        let description: FrozenSelection = serde_json::from_slice(description_bytes)
            .map_err(|_| RegistryError::ValidationRejected)?;
        let components: Vec<_> = PATHS.into_iter().map(lookup).collect::<Result<_, _>>()?;
        let sizes: [u64; 9] = components
            .iter()
            .map(|(_, size)| *size)
            .collect::<Vec<_>>()
            .try_into()
            .map_err(|_| RegistryError::ValidationRejected)?;
        let identities = SelectedIdentities {
            provider_833: components[0].0,
            provider_1234: components[1].0,
            base_encoder: components[2].0,
            prompt_833: components[3].0,
            prompt_1234: components[4].0,
            prompt_833_canonical: ModelDigest::parse(
                &description
                    .general_providers
                    .provider_833
                    .inference_contract_sha256,
            )
            .map_err(|_| RegistryError::ValidationRejected)?,
            prompt_1234_canonical: ModelDigest::parse(
                &description
                    .general_providers
                    .provider_1234
                    .inference_contract_sha256,
            )
            .map_err(|_| RegistryError::ValidationRejected)?,
            spam_head: components[5].0,
            phishing_head: components[6].0,
            spam_calibration: components[7].0,
            phishing_calibration: components[8].0,
            language: language.to_owned(),
        };
        if language.is_empty() || language.len() > 64 {
            return Err(RegistryError::ValidationRejected);
        }
        identities.verify_selection(description_bytes, description_digest)?;
        Ok(Self {
            identities,
            sizes,
            description_digest,
        })
    }

    pub fn identities(&self) -> &SelectedIdentities {
        &self.identities
    }

    /// Verify and prepare snapshots; mismatched manifest lengths never activate.
    pub fn prepare(
        &self,
        registry: &SelectedRegistry,
        description: &[u8],
    ) -> Result<SelectedCandidate, RegistryError> {
        let candidate =
            registry.prepare_verified(&self.identities, description, self.description_digest)?;
        if candidate
            .bundle
            .parts
            .iter()
            .zip(self.sizes)
            .any(|(part, size)| u64::try_from(part.bytes().len()).ok() != Some(size))
        {
            return Err(RegistryError::ValidationRejected);
        }
        Ok(candidate)
    }
}
