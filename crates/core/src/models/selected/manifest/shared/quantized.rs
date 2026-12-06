//! Preliminary derivative preparation; neither model admission nor provenance proof.
//!
//! A separately signed use grant binds the exact record bytes. Its assertions
//! about quantization and derivation still require independent verification.
use super::*;
use crate::models::selected::manifest::{LanguageCandidate, use_authority::SignedUseInputs};
use serde::Deserialize;

const MAX_RECORD_BYTES: usize = 4096;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub(crate) enum QuantizedFormat {
    Q8_0,
    Q4KM,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct IdentityRecord {
    sha256: String,
    size: u64,
}

impl IdentityRecord {
    fn identity(&self) -> Result<FileIdentity, RegistryError> {
        if self.size == 0 {
            return Err(RegistryError::ValidationRejected);
        }
        Ok(FileIdentity {
            digest: ModelDigest::parse(&self.sha256)
                .map_err(|_| RegistryError::ValidationRejected)?,
            size: self.size,
        })
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct DerivativeRecord {
    schema: String,
    original_manifest_sha256: String,
    original_base: IdentityRecord,
    derivative: IdentityRecord,
    format: String,
    adapter_833: IdentityRecord,
    adapter_1234: IdentityRecord,
}

fn same(a: FileIdentity, b: FileIdentity) -> bool {
    a.digest == b.digest && a.size == b.size
}

// Both grants must be evaluated using exactly the same host trust observation.
fn matching_contexts(original: &SignedUseInputs<'_>, derivative: &SignedUseInputs<'_>) -> bool {
    let a = original.context;
    let b = derivative.context;
    original.issuer_public_key == derivative.issuer_public_key
        && original.status_bytes == derivative.status_bytes
        && original.status_signature == derivative.status_signature
        && a.description_digest == b.description_digest
        && a.installation_digest == b.installation_digest
        && a.status_digest == b.status_digest
        && a.minimum_status_revision == b.minimum_status_revision
        && a.now_utc_seconds == b.now_utc_seconds
        && a.maximum_status_age_seconds == b.maximum_status_age_seconds
        && a.maximum_grant_lifetime_seconds == b.maximum_grant_lifetime_seconds
}

/// No file handles, native entry point or model-use authorization are exposed.
#[allow(dead_code)]
pub(crate) struct QuantizedPrepared {
    inner: Option<QuantizedInner>,
    pid: u32,
}

struct QuantizedInner {
    base: Arc<SealedSnapshot>,
    adapters: [Option<Arc<SealedSnapshot>>; 2],
    derivative: FileIdentity,
    format: QuantizedFormat,
    adapter_identities: [FileIdentity; 2],
    profile: SelectedModelProfile,
    candidate: PreliminaryLanguageBoundCandidate,
    binding: SelectedExecutionBinding,
    record_digest: ModelDigest,
    derivative_grant: ModelDigest,
    derivative_grant_id: ModelDigest,
    observed: bool,
}

impl Drop for QuantizedPrepared {
    fn drop(&mut self) {
        if self.pid != std::process::id() {
            if let Some(inner) = self.inner.take() {
                std::mem::forget(inner);
            }
        }
    }
}

#[allow(dead_code)]
impl SharedSelection<'_> {
    pub(crate) fn prepare_quantized(
        &self,
        registry: &SelectedRegistry,
        description: &[u8],
        original: &SignedUseInputs<'_>,
        derivative_use: &SignedUseInputs<'_>,
        record_bytes: &[u8],
        profile: SelectedModelProfile,
    ) -> Result<QuantizedPrepared, RegistryError> {
        if !registry.shared_model_snapshots || record_bytes.len() > MAX_RECORD_BYTES {
            return Err(RegistryError::InvalidConfiguration);
        }
        let record: DerivativeRecord =
            serde_json::from_slice(record_bytes).map_err(|_| RegistryError::ValidationRejected)?;
        let selected = self.selected;
        let record_digest = ModelDigest(Sha256::digest(record_bytes).into());
        let source = record.original_base.identity()?;
        let derivative = record.derivative.identity()?;
        let adapters = [
            record.adapter_833.identity()?,
            record.adapter_1234.identity()?,
        ];
        let format = match record.format.as_str() {
            "Q8_0" => QuantizedFormat::Q8_0,
            "Q4_K_M" => QuantizedFormat::Q4KM,
            _ => return Err(RegistryError::ValidationRejected),
        };
        if record.schema != "fdec-quantized-shared-lineage/v1"
            || ModelDigest::parse(&record.original_manifest_sha256)
                .map_err(|_| RegistryError::ValidationRejected)?
                != selected.manifest_digest
            || !same(
                source,
                FileIdentity {
                    digest: selected.identities.base_encoder,
                    size: selected.sizes[2],
                },
            )
            || !same(adapters[0], self.adapters[0])
            || !same(adapters[1], self.adapters[1])
            || derivative.digest == source.digest
            || adapters
                .iter()
                .any(|adapter| adapter.digest == derivative.digest)
            || original.context.manifest_digest != selected.manifest_digest
            || original.context.description_digest != selected.description_digest
            || derivative_use.context.manifest_digest != record_digest
            || !matching_contexts(original, derivative_use)
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        let language = &selected.identities.language;
        let original_details = original.verified_language_details(language)?;
        let derivative_details = derivative_use.verified_language_details(language)?;
        if original_details.grant_id == derivative_details.grant_id {
            return Err(RegistryError::ValidationRejected);
        }
        // All original model files are verified by streaming; only small
        // metadata is retained. The public nonempty role profile is unchanged.
        let metadata = registry.prepare_with_model_mask(
            &selected.identities,
            description,
            selected.description_digest,
            selected.sizes,
            [false; 3],
        )?;
        let candidate = PreliminaryLanguageBoundCandidate {
            candidate: LanguageCandidate::Profiled(Box::new(metadata)),
            manifest_digest: selected.manifest_digest,
            description_digest: selected.description_digest,
            installation_digest: original.context.installation_digest,
            issuer_public_key: *original.issuer_public_key,
            grant_digest: original_details.grant_digest,
            native_preparation_active: std::sync::atomic::AtomicBool::new(false),
            origin_pid: std::process::id(),
        };
        let observation = candidate.observe_verified_use(original)?;
        let binding = SelectedExecutionBinding::from_observation(&observation);
        let seal = |identity: FileIdentity| -> Result<Arc<SealedSnapshot>, RegistryError> {
            let snapshot = registry
                .cache
                .prepare_with_storage(identity.digest, "gguf", true)?
                .snapshot;
            if u64::try_from(snapshot.bytes().len()).ok() != Some(identity.size) {
                return Err(RegistryError::IntegrityMismatch);
            }
            Ok(Arc::new(snapshot.seal_for_native()?))
        };
        let base = seal(derivative)?;
        let wanted = [profile.provider_833(), profile.provider_1234()];
        let mut retained = [None, None];
        for index in 0..2 {
            if wanted[index] {
                retained[index] = Some(seal(adapters[index])?);
            }
        }
        let mut prepared = QuantizedPrepared {
            inner: Some(QuantizedInner {
                base,
                adapters: retained,
                derivative,
                format,
                adapter_identities: adapters,
                profile,
                candidate,
                binding,
                record_digest,
                derivative_grant: derivative_details.grant_digest,
                derivative_grant_id: derivative_details.grant_id,
                observed: false,
            }),
            pid: std::process::id(),
        };
        prepared.recheck(original, derivative_use)?;
        Ok(prepared)
    }
}

#[allow(dead_code)]
impl QuantizedPrepared {
    pub(crate) fn recheck(
        &mut self,
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
    ) -> Result<(), RegistryError> {
        if self.pid != std::process::id() {
            return Err(RegistryError::Unavailable);
        }
        let inner = self.inner.as_mut().ok_or(RegistryError::Unavailable)?;
        inner.observed = false;
        if !matching_contexts(original, derivative)
            || derivative.context.manifest_digest != inner.record_digest
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        let observed = inner.candidate.observe_verified_use(original)?;
        if !inner
            .binding
            .matches(&SelectedExecutionBinding::from_observation(&observed))
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        let details = derivative.verified_language_details(inner.candidate.language())?;
        if details.grant_digest != inner.derivative_grant
            || details.grant_id != inner.derivative_grant_id
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        inner.observed = true;
        Ok(())
    }

    pub(crate) fn checked(&self) -> Result<QuantizedChecked<'_>, RegistryError> {
        if self.pid != std::process::id() {
            return Err(RegistryError::Unavailable);
        }
        let inner = self.inner.as_ref().ok_or(RegistryError::Unavailable)?;
        if !inner.observed {
            return Err(RegistryError::Unavailable);
        }
        Ok(QuantizedChecked {
            inner,
            pid: self.pid,
        })
    }
}

#[allow(dead_code)]
pub(crate) struct QuantizedChecked<'a> {
    inner: &'a QuantizedInner,
    pid: u32,
}

#[allow(dead_code)]
impl QuantizedChecked<'_> {
    fn check(&self) -> Result<(), RegistryError> {
        if self.pid != std::process::id() {
            Err(RegistryError::Unavailable)
        } else {
            Ok(())
        }
    }
    pub(crate) fn profile(&self) -> Result<SelectedModelProfile, RegistryError> {
        self.check()?;
        Ok(self.inner.profile)
    }
    pub(crate) fn format(&self) -> Result<QuantizedFormat, RegistryError> {
        self.check()?;
        Ok(self.inner.format)
    }
    pub(crate) fn base(&self) -> Result<(ModelDigest, u64), RegistryError> {
        self.check()?;
        Ok((self.inner.derivative.digest, self.inner.derivative.size))
    }
    pub(crate) fn adapter(
        &self,
        index: usize,
    ) -> Result<Option<(ModelDigest, u64)>, RegistryError> {
        self.check()?;
        let snapshot = self
            .inner
            .adapters
            .get(index)
            .ok_or(RegistryError::ValidationRejected)?;
        let id = self.inner.adapter_identities[index];
        Ok(snapshot.as_ref().map(|_| (id.digest, id.size)))
    }
    #[cfg(test)]
    pub(crate) fn test_snapshot(
        &self,
        index: usize,
    ) -> Result<Option<&SealedSnapshot>, RegistryError> {
        self.check()?;
        match index {
            0 => Ok(Some(&self.inner.base)),
            1 | 2 => Ok(self.inner.adapters[index - 1].as_deref()),
            _ => Err(RegistryError::ValidationRejected),
        }
    }
}
