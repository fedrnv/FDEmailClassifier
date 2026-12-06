//! Internal preparation of a shared base and role-specific adapters.
//!
//! These checked snapshots are not model admission, a rights decision, a
//! qualified tokenizer guard, or an active classifier. The caller must supply
//! independently trusted manifest and use inputs and recheck them at every
//! required boundary. No worker consumes this type yet.

use super::{
    Component, Manifest, ManifestSelection, PreliminaryLanguageBoundCandidate, RegistryError,
};
use crate::models::{ModelDigest, SealedSnapshot, selected::SelectedRegistry};
use crate::runtime::selected::{SelectedExecutionBinding, SelectedModelProfile};
use sha2::{Digest, Sha256};
use std::sync::Arc;

pub(crate) mod quantized;

const ADAPTER_PATHS: [&str; 2] = [
    "providers/833_step650/adapter-f16.gguf",
    "providers/1234_step960/adapter-f16.gguf",
];

#[derive(Clone, Copy)]
struct FileIdentity {
    digest: ModelDigest,
    size: u64,
}

/// The manifest bytes must be the exact bytes previously checked by selection.
/// The existing selection boundary is responsible for authenticating its input.
#[allow(dead_code)]
pub(crate) struct SharedSelection<'a> {
    selected: &'a ManifestSelection,
    adapters: [FileIdentity; 2],
    manifest_bytes: Vec<u8>,
}

#[allow(dead_code)]
impl<'a> SharedSelection<'a> {
    pub(crate) fn from_selection(
        selected: &'a ManifestSelection,
        manifest_bytes: &[u8],
    ) -> Result<Self, RegistryError> {
        if manifest_bytes.len() > super::MAX_MANIFEST_BYTES
            || ModelDigest(Sha256::digest(manifest_bytes).into()) != selected.manifest_digest
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        // The exact bytes have already passed the selected manifest parser,
        // including duplicate-path, size and digest validation.
        let manifest: Manifest = serde_json::from_slice(manifest_bytes)
            .map_err(|_| RegistryError::ValidationRejected)?;
        let mut adapters = Vec::with_capacity(2);
        for path in ADAPTER_PATHS {
            let record = manifest
                .files
                .iter()
                .find(|f| f.path == path)
                .ok_or(RegistryError::ValidationRejected)?;
            adapters.push(FileIdentity {
                digest: ModelDigest::parse(&record.sha256)
                    .map_err(|_| RegistryError::ValidationRejected)?,
                size: record.size,
            });
        }
        let adapters: [FileIdentity; 2] = adapters
            .try_into()
            .map_err(|_| RegistryError::ValidationRejected)?;
        let base = selected.identities.base_encoder;
        if adapters[0].digest == adapters[1].digest
            || adapters.iter().any(|adapter| adapter.digest == base)
        {
            return Err(RegistryError::ValidationRejected);
        }
        Ok(Self {
            selected,
            adapters,
            manifest_bytes: manifest_bytes.to_vec(),
        })
    }

    // Descendant modules can access parent-private fields. Reconstruct the
    // original mapping from the exact digest-bound bytes at every preparation,
    // rather than trusting a possibly fabricated in-memory selection.
    fn original_selection(
        &self,
        description: &[u8],
        signed: &crate::models::selected::use_authority::SignedUseInputs<'_>,
    ) -> Result<ManifestSelection, RegistryError> {
        let fresh = ManifestSelection::from_manifest(
            &self.manifest_bytes,
            signed.context.manifest_digest,
            description,
            &self.selected.identities.language,
        )?;
        let a = &self.selected.identities;
        let b = &fresh.identities;
        let ids = |x: &crate::models::selected::SelectedIdentities| {
            [
                x.provider_833,
                x.provider_1234,
                x.base_encoder,
                x.prompt_833,
                x.prompt_1234,
                x.prompt_833_canonical,
                x.prompt_1234_canonical,
                x.spam_head,
                x.phishing_head,
                x.spam_calibration,
                x.phishing_calibration,
            ]
        };
        let fresh_shared = SharedSelection::from_selection(&fresh, &self.manifest_bytes)?;
        if self.selected.manifest_digest != fresh.manifest_digest
            || self.selected.description_digest != fresh.description_digest
            || self.selected.sizes != fresh.sizes
            || a.language != b.language
            || ids(a) != ids(b)
            || self
                .adapters
                .iter()
                .zip(fresh_shared.adapters)
                .any(|(a, b)| a.digest != b.digest || a.size != b.size)
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        Ok(fresh)
    }
}

// F16 preparation state and its capability constructor live in a sibling
// module whose private fields cannot be assembled by derivative code.
mod original {
    use super::*;
    #[allow(dead_code)]
    impl SharedSelection<'_> {
        /// Retain the single verified base and only adapters selected by `profile`.
        /// This deliberately requires the registry's shared sealed-file mode so a
        /// native lease and its candidate share one quota-accounted reservation.
        pub(crate) fn prepare(
            &self,
            registry: &SelectedRegistry,
            description: &[u8],
            signed: &crate::models::selected::use_authority::SignedUseInputs<'_>,
            profile: SelectedModelProfile,
        ) -> Result<SharedPrepared, RegistryError> {
            if !registry.shared_model_snapshots {
                return Err(RegistryError::InvalidConfiguration);
            }
            let selected = self.original_selection(description, signed)?;
            let trusted = SharedSelection::from_selection(&selected, &self.manifest_bytes)?;
            // Existing preparation verifies the selected description, all small
            // components and both merged providers, retaining only the base.
            let base_only = SelectedModelProfile::new(false, false, true)
                .map_err(|_| RegistryError::InvalidConfiguration)?;
            let candidate = selected.prepare_language_bound_preliminary_use_with_profile(
                registry,
                description,
                signed,
                base_only,
            )?;
            let observation = candidate.observe_verified_use(signed)?;
            let binding = SelectedExecutionBinding::from_observation(&observation);
            let base_snapshot = candidate
                .candidate
                .component(Component::BaseEncoder)
                .ok_or(RegistryError::IntegrityMismatch)?;
            if base_snapshot.digest() != selected.identities.base_encoder
                || u64::try_from(base_snapshot.bytes().len()).ok() != Some(selected.sizes[2])
            {
                return Err(RegistryError::IntegrityMismatch);
            }
            let base = Arc::new(base_snapshot.seal_for_native()?);
            let wanted = [profile.provider_833(), profile.provider_1234()];
            let mut adapters: [Option<Arc<SealedSnapshot>>; 2] = [None, None];
            for index in 0..2 {
                if wanted[index] {
                    let expected = trusted.adapters[index];
                    let snapshot = registry
                        .cache
                        .prepare_with_storage(expected.digest, "gguf", true)?
                        .snapshot;
                    if u64::try_from(snapshot.bytes().len()).ok() != Some(expected.size) {
                        return Err(RegistryError::ValidationRejected);
                    }
                    adapters[index] = Some(Arc::new(snapshot.seal_for_native()?));
                }
            }
            Ok(SharedPrepared {
                inner: Some(SharedInner {
                    base,
                    adapters,
                    identities: trusted.adapters,
                    base_identity: FileIdentity {
                        digest: selected.identities.base_encoder,
                        size: selected.sizes[2],
                    },
                    profile,
                    candidate,
                    binding,
                    observed: true,
                }),
                pid: std::process::id(),
            })
        }
    }

    struct SharedInner {
        base: Arc<SealedSnapshot>,
        adapters: [Option<Arc<SealedSnapshot>>; 2],
        identities: [FileIdentity; 2],
        base_identity: FileIdentity,
        profile: SelectedModelProfile,
        candidate: PreliminaryLanguageBoundCandidate,
        binding: SelectedExecutionBinding,
        observed: bool,
    }

    /// A point-in-time preliminary check and protected files, not a model-use grant.
    #[allow(dead_code)]
    pub(crate) struct SharedPrepared {
        inner: Option<SharedInner>,
        pid: u32,
    }

    impl Drop for SharedPrepared {
        fn drop(&mut self) {
            if self.pid != std::process::id() {
                // In a forked child, inherited reservations may contain locks from
                // vanished threads. The operating system releases them at exit.
                if let Some(inner) = self.inner.take() {
                    std::mem::forget(inner);
                }
            }
        }
    }

    #[allow(dead_code)]
    impl SharedPrepared {
        /// Invalidate the previous observation before checking fresh signed inputs.
        pub(crate) fn recheck(
            &mut self,
            signed: &crate::models::selected::use_authority::SignedUseInputs<'_>,
        ) -> Result<(), RegistryError> {
            if self.pid != std::process::id() {
                return Err(RegistryError::Unavailable);
            }
            let inner = self.inner.as_mut().ok_or(RegistryError::Unavailable)?;
            inner.observed = false;
            let checked = inner.candidate.observe_verified_use(signed)?;
            if !inner
                .binding
                .matches(&SelectedExecutionBinding::from_observation(&checked))
            {
                return Err(RegistryError::IntegrityMismatch);
            }
            inner.observed = true;
            Ok(())
        }

        /// Borrow identities after a successful observation. No file or model
        /// handles are exposed. A future native bridge needs its own PID guard at
        /// the actual use boundary, including inputs retained before a fork.
        pub(crate) fn checked(&self) -> Result<CheckedShared<'_>, RegistryError> {
            if self.pid != std::process::id() {
                return Err(RegistryError::Unavailable);
            }
            let inner = self.inner.as_ref().ok_or(RegistryError::Unavailable)?;
            if !inner.observed {
                return Err(RegistryError::Unavailable);
            }
            Ok(CheckedShared {
                inner,
                pid: self.pid,
            })
        }

        /// Open only the protected components of this exact rechecked candidate.
        /// The returned owner borrows this preparation exclusively and does not
        /// expose contexts, file handles, outputs, or model-use authority.
        #[cfg(feature = "llama-cpp-shared-lora")]
        pub(crate) fn open_native<'a>(
            &'a mut self,
            signed: &crate::models::selected::use_authority::SignedUseInputs<'_>,
            config: crate::inference::Configuration,
            control: &crate::inference::Control,
        ) -> Result<SharedNativeSession<'a>, SharedOpenError> {
            use crate::inference::InferenceError;
            self.recheck(signed)?;
            if control.should_stop() {
                return Err(SharedOpenError::Native(InferenceError::Cancelled));
            }
            let inputs = self.native_inputs()?;
            let group = crate::inference::open_shared_native_group(inputs, config, control)
                .map_err(SharedOpenError::Native)?;
            if control.should_stop() {
                return Err(SharedOpenError::Native(InferenceError::Cancelled));
            }
            self.recheck(signed)?;
            #[cfg(all(test, feature = "synthetic-fixtures"))]
            if TEST_CANCEL_AFTER_RECHECK.swap(false, std::sync::atomic::Ordering::SeqCst) {
                control.cancel();
            }
            if control.should_stop() {
                return Err(SharedOpenError::Native(InferenceError::Cancelled));
            }
            Ok(SharedNativeSession {
                group,
                _prepared: std::marker::PhantomData,
            })
        }
    }

    #[cfg(all(
        test,
        feature = "llama-cpp-shared-lora",
        feature = "synthetic-fixtures"
    ))]
    static TEST_CANCEL_AFTER_RECHECK: std::sync::atomic::AtomicBool =
        std::sync::atomic::AtomicBool::new(false);

    #[cfg(all(
        test,
        feature = "llama-cpp-shared-lora",
        feature = "synthetic-fixtures"
    ))]
    pub(crate) fn test_cancel_after_recheck() {
        TEST_CANCEL_AFTER_RECHECK.store(true, std::sync::atomic::Ordering::SeqCst);
    }

    // Keep F16 capability fields in a sibling-private module. Derivative code
    // cannot construct this token even though it is a child of the shared module.
    #[cfg(feature = "llama-cpp-shared-lora")]
    mod f16_capability {
        use super::*;
        impl SharedPrepared {
            #[cfg(feature = "llama-cpp-shared-lora")]
            pub(super) fn native_inputs(&mut self) -> Result<NativeBoundInputs<'_>, RegistryError> {
                use crate::inference::AdmittedModel;
                if self.pid != std::process::id() {
                    return Err(RegistryError::Unavailable);
                }
                let inner = self.inner.as_ref().ok_or(RegistryError::Unavailable)?;
                if !inner.observed {
                    return Err(RegistryError::Unavailable);
                }
                let expected = [inner.profile.provider_833(), inner.profile.provider_1234()];
                if inner.adapters.each_ref().map(Option::is_some) != expected {
                    return Err(RegistryError::IntegrityMismatch.into());
                }
                let model = |snapshot: &SealedSnapshot,
                             id: FileIdentity|
                 -> Result<AdmittedModel, RegistryError> {
                    if snapshot.digest() != id.digest
                        || std::fs::metadata(snapshot.path())
                            .map_err(|_| RegistryError::Unavailable)?
                            .len()
                            != id.size
                    {
                        return Err(RegistryError::IntegrityMismatch);
                    }
                    // This temporary internal wrapper supplies the existing native
                    // interface; it does not assert admission and is never returned.
                    Ok(AdmittedModel {
                        path: snapshot.path.clone(),
                        lease: snapshot._lease.clone(),
                        evaluated_prompt: None,
                    })
                };
                let base = model(&inner.base, inner.base_identity)?;
                let first = inner.adapters[0]
                    .as_deref()
                    .map(|s| model(s, inner.identities[0]))
                    .transpose()?;
                let second = inner.adapters[1]
                    .as_deref()
                    .map(|s| model(s, inner.identities[1]))
                    .transpose()?;
                let security = inner.profile.base_encoder();
                if self.pid != std::process::id() {
                    return Err(RegistryError::Unavailable.into());
                }
                Ok(NativeBoundInputs {
                    base,
                    first,
                    second,
                    security,
                    pid: self.pid,
                    _prepared: std::marker::PhantomData,
                })
            }
        }
        /// A one-use internal capability whose fields can only be constructed in
        /// this module after rechecking the retained preparation and role identities.
        /// It is consumed immediately at the native boundary and is never returned.
        #[cfg(feature = "llama-cpp-shared-lora")]
        pub(crate) struct NativeBoundInputs<'a> {
            base: crate::inference::AdmittedModel,
            first: Option<crate::inference::AdmittedModel>,
            second: Option<crate::inference::AdmittedModel>,
            security: bool,
            pid: u32,
            _prepared: std::marker::PhantomData<&'a mut SharedPrepared>,
        }

        #[cfg(feature = "llama-cpp-shared-lora")]
        impl NativeBoundInputs<'_> {
            pub(crate) fn into_models(
                self,
            ) -> Result<
                (
                    crate::inference::AdmittedModel,
                    Option<crate::inference::AdmittedModel>,
                    Option<crate::inference::AdmittedModel>,
                    bool,
                ),
                crate::inference::InferenceError,
            > {
                if self.pid != std::process::id() {
                    // A child must not drop inherited reservation locks.
                    std::mem::forget(self);
                    return Err(crate::inference::InferenceError::BackendUnavailable);
                }
                Ok((self.base, self.first, self.second, self.security))
            }
        }
    }
    #[cfg(feature = "llama-cpp-shared-lora")]
    pub(crate) use f16_capability::NativeBoundInputs;

    #[cfg(feature = "llama-cpp-shared-lora")]
    #[derive(Debug)]
    #[allow(dead_code)] // A future bridge consumer may distinguish verification failures.
    pub(crate) enum SharedOpenError {
        Verification(RegistryError),
        Native(crate::inference::InferenceError),
    }
    #[cfg(feature = "llama-cpp-shared-lora")]
    impl From<RegistryError> for SharedOpenError {
        fn from(error: RegistryError) -> Self {
            Self::Verification(error)
        }
    }

    /// No production access to role models is provided by this intermediate owner.
    #[cfg(feature = "llama-cpp-shared-lora")]
    #[allow(dead_code)]
    pub(crate) struct SharedNativeSession<'a> {
        group: crate::inference::SharedNativeGroup,
        _prepared: std::marker::PhantomData<&'a mut SharedPrepared>,
    }

    #[cfg(all(test, feature = "llama-cpp-shared-lora"))]
    impl SharedNativeSession<'_> {
        pub(crate) fn test_role_mask(&self) -> Result<[bool; 3], crate::inference::InferenceError> {
            self.group.test_role_mask()
        }
        pub(crate) fn test_features(
            &mut self,
            role: usize,
            input: &str,
            control: &crate::inference::Control,
        ) -> Result<Vec<f32>, crate::inference::InferenceError> {
            self.group.test_features(role, input, control)
        }
        pub(crate) fn test_guard(
            &mut self,
            role: usize,
            input: &str,
            purpose: crate::inference::GuardPurpose,
        ) -> Result<(), crate::inference::InferenceError> {
            self.group.test_guard(role, input, purpose)
        }
    }

    /// References cannot outlive the prepared object or survive a mutable recheck.
    #[allow(dead_code)]
    pub(crate) struct CheckedShared<'a> {
        inner: &'a SharedInner,
        pid: u32,
    }

    #[allow(dead_code)]
    impl CheckedShared<'_> {
        fn check_pid(&self) -> Result<(), RegistryError> {
            if self.pid != std::process::id() {
                return Err(RegistryError::Unavailable);
            }
            Ok(())
        }
        pub(crate) fn profile(&self) -> Result<SelectedModelProfile, RegistryError> {
            self.check_pid()?;
            Ok(self.inner.profile)
        }
        pub(crate) fn base(&self) -> Result<(ModelDigest, u64), RegistryError> {
            self.check_pid()?;
            Ok((
                self.inner.base_identity.digest,
                self.inner.base_identity.size,
            ))
        }
        pub(crate) fn adapter_833(&self) -> Result<Option<(ModelDigest, u64)>, RegistryError> {
            self.check_pid()?;
            Ok(self.inner.adapters[0].as_ref().map(|_| {
                (
                    self.inner.identities[0].digest,
                    self.inner.identities[0].size,
                )
            }))
        }
        pub(crate) fn adapter_1234(&self) -> Result<Option<(ModelDigest, u64)>, RegistryError> {
            self.check_pid()?;
            Ok(self.inner.adapters[1].as_ref().map(|_| {
                (
                    self.inner.identities[1].digest,
                    self.inner.identities[1].size,
                )
            }))
        }
        pub(crate) fn adapter_scale(&self) -> Result<f32, RegistryError> {
            self.check_pid()?;
            Ok(1.0)
        }
        // Test-only access verifies seals and reservation lifetimes. Production
        // code cannot extract a file lease or path from this preparation.
        #[cfg(test)]
        pub(crate) fn test_snapshot(
            &self,
            index: usize,
        ) -> Result<Option<&SealedSnapshot>, RegistryError> {
            self.check_pid()?;
            match index {
                0 => Ok(Some(&self.inner.base)),
                1 | 2 => Ok(self.inner.adapters[index - 1].as_deref()),
                _ => Err(RegistryError::ValidationRejected),
            }
        }
    }
}

#[cfg(all(
    test,
    feature = "llama-cpp-shared-lora",
    feature = "synthetic-fixtures"
))]
pub(crate) use original::test_cancel_after_recheck;
#[cfg(feature = "llama-cpp-shared-lora")]
pub(crate) use original::{NativeBoundInputs, SharedOpenError};
