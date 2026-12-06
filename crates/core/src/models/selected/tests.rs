use super::*;
use serde_json::json;
use std::fs;
use std::sync::Barrier;
use std::sync::atomic::{AtomicU64, Ordering};
use std::thread;

#[cfg(all(target_os = "linux", target_pointer_width = "64"))]
mod shared_binding_tests;

static CACHE_SEQUENCE: AtomicU64 = AtomicU64::new(0);

struct Cache {
    root: PathBuf,
    paths: Vec<PathBuf>,
}
impl Cache {
    fn new() -> Self {
        let root = std::env::temp_dir().join(format!(
            "fdec-bundle-{}-{}-{}",
            std::process::id(),
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos(),
            CACHE_SEQUENCE.fetch_add(1, Ordering::Relaxed)
        ));
        fs::create_dir(&root).unwrap();
        Self {
            root,
            paths: Vec::new(),
        }
    }
    fn put(&mut self, extension: &str, data: &[u8]) -> ModelDigest {
        let digest = ModelDigest(Sha256::digest(data).into());
        let path = self.root.join(format!("{}.{extension}", digest.to_hex()));
        assert_eq!(path.parent(), Some(self.root.as_path()));
        fs::write(&path, data).unwrap();
        if !self.paths.contains(&path) {
            self.paths.push(path);
        }
        digest
    }
    fn fixture(&mut self, version: u8) -> SelectedIdentities {
        let prompt = serde_json::to_vec(&json!({"schema":"fdec-mlx-classifier-inference/v1",
            "training_prompt_sha256":"a".repeat(64),"system":"Synthetic system.",
            "message_encoding":"system-then-user-canonical-subject-body-json/v1",
            "chat_template_options":{"tokenize":true,"return_dict":false,"add_generation_prompt":true,"enable_thinking":false},
            "model_id":"Qwen/Qwen3-0.6B","model_revision":"c1899de289a04d12100db370d81485cdf75e47ca",
            "max_prompt_tokens":2048,"max_new_tokens":512,"decoding":"greedy-stop-strict-classification-json/v1"})).unwrap();
        let provider_833 = self.put("gguf", &[b'a', version]);
        let provider_1234 = self.put("gguf", &[b'b', version]);
        let base_encoder = self.put("gguf", &[b'c', version]);
        let prompt_833 = self.put("json", &prompt);
        let prompt_1234 = prompt_833;
        let (spam_head, spam_calibration) = self.security(1.0, "security:spam");
        let (phishing_head, phishing_calibration) = self.security(-1.0, "security:phishing");
        SelectedIdentities {
            provider_833,
            provider_1234,
            base_encoder,
            prompt_833,
            prompt_1234,
            prompt_833_canonical: prompt_833,
            prompt_1234_canonical: prompt_1234,
            spam_head,
            phishing_head,
            spam_calibration,
            phishing_calibration,
            language: "und".into(),
        }
    }
    fn security(&mut self, bias: f32, role: &str) -> (ModelDigest, ModelDigest) {
        let header = serde_json::to_vec(&json!({"__metadata__":null,
            "bias":{"dtype":"F32","shape":[1],"data_offsets":[0,4]},
            "weight":{"dtype":"F32","shape":[1,1024],"data_offsets":[4,4100]}}))
        .unwrap();
        let mut bytes = (header.len() as u64).to_le_bytes().to_vec();
        bytes.extend(header);
        bytes.extend(bias.to_le_bytes());
        bytes.extend(vec![0u8; 4096]);
        let head = self.put("safetensors", &bytes);
        let doc = json!({"schema":"fdec-margin-calibration/v1","score_kind":"binary-logit-margin/v1",
            "probabilities_estimated":false,"fit_role":"validation-only",
            "model":{"id":"synthetic","revision":"synthetic","sha256":head.to_hex()},
            "min_class_support":20,"min_tail_support":20,"policies":{"und":{(role):{"status":"supported",
                "reason":"empirical_tails","minimum":-3.0,"maximum":3.0,"negative_cut":-1.0,
                "positive_cut":1.0,"threshold":0.0,"negative_support":30,"positive_support":30,
                "unmeasured_validation_rows":0}}}});
        (head, self.put("json", &serde_json::to_vec(&doc).unwrap()))
    }
}
impl Drop for Cache {
    fn drop(&mut self) {
        for path in &self.paths {
            if path.parent() == Some(self.root.as_path()) {
                let _ = fs::remove_file(path);
            }
        }
        let _ = fs::remove_dir(&self.root);
    }
}

#[cfg(target_os = "linux")]
#[test]
fn linux_bundle_staging_keeps_selected_leases_and_budget() {
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let registry = SelectedRegistry::with_budget(&cache.root, 8192, 65536).unwrap();
    registry
        .activate(registry.prepare(&ids).unwrap(), 0, |_| true)
        .unwrap();
    let held = registry.view().unwrap();
    let before = registry.budget_status().unwrap().used_bytes;
    let staged = held.bundle().unwrap().seal_for_native().unwrap();
    assert!(staged.provider_833().digest() == ids.provider_833);
    assert!(staged.provider_1234().digest() == ids.provider_1234);
    assert!(staged.base_encoder().digest() == ids.base_encoder);
    assert_eq!(fs::read(staged.provider_833().path()).unwrap(), b"a\x01");
    assert_eq!(registry.budget_status().unwrap().used_bytes, before + 6);
    let remaining = Arc::clone(staged.base_encoder());
    drop(staged);
    assert_eq!(registry.budget_status().unwrap().used_bytes, before + 2);
    assert_eq!(fs::read(remaining.path()).unwrap(), b"c\x01");
    drop(remaining);
    assert_eq!(registry.budget_status().unwrap().used_bytes, before);
    assert_eq!(registry.view().unwrap().revision(), 1);
}

#[cfg(target_os = "linux")]
#[test]
fn linux_bundle_partial_failure_releases_copies_without_changing_selection() {
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let probe = SelectedRegistry::with_budget(&cache.root, 8192, 65536).unwrap();
    let candidate = probe.prepare(&ids).unwrap();
    let base = probe.budget_status().unwrap().used_bytes;
    drop(candidate);
    drop(probe);
    for extra in [2, 4] {
        let registry = SelectedRegistry::with_budget(&cache.root, 8192, base + extra).unwrap();
        registry
            .activate(registry.prepare(&ids).unwrap(), 0, |_| true)
            .unwrap();
        let before = registry.budget_status().unwrap().used_bytes;
        let view = registry.view().unwrap();
        assert!(matches!(
            view.bundle().unwrap().seal_for_native(),
            Err(RegistryError::BudgetExceeded)
        ));
        assert_eq!(registry.budget_status().unwrap().used_bytes, before);
        assert_eq!(registry.view().unwrap().revision(), 1);
        assert!(
            view.bundle()
                .unwrap()
                .component(Component::Provider833)
                .digest()
                == ids.provider_833
        );
    }
}

#[cfg(windows)]
fn has_entry(root: &Path, path: &Path) -> bool {
    fs::read_dir(root)
        .unwrap()
        .any(|entry| Some(entry.unwrap().file_name().as_os_str()) == path.file_name())
}

#[cfg(windows)]
#[test]
fn windows_bundle_staging_keeps_roles_and_leases_across_selection_changes() {
    let mut cache = Cache::new();
    let a = cache.fixture(1);
    let b = cache.fixture(2);
    let registry = SelectedRegistry::with_budget(&cache.root, 8192, 65536).unwrap();
    registry
        .activate(registry.prepare(&a).unwrap(), 0, |_| true)
        .unwrap();
    let held = registry.view().unwrap();
    let before = registry.budget_status().unwrap().used_bytes;
    let staged = held
        .bundle()
        .unwrap()
        .windows_for_native(&cache.root)
        .unwrap();
    assert!(staged.provider_833().digest() == a.provider_833);
    assert!(staged.provider_1234().digest() == a.provider_1234);
    assert!(staged.base_encoder().digest() == a.base_encoder);
    assert_eq!(registry.budget_status().unwrap().used_bytes, before + 6);
    let paths = [
        staged.provider_833().path.clone(),
        staged.provider_1234().path.clone(),
        staged.base_encoder().path.clone(),
    ];
    assert!(
        paths
            .iter()
            .all(|path| has_entry(&cache.root, path) && fs::File::open(path).is_err())
    );
    registry
        .activate(registry.prepare(&b).unwrap(), 1, |_| true)
        .unwrap();
    assert!(staged.provider_833().digest() == a.provider_833);
    assert!(
        registry
            .view()
            .unwrap()
            .bundle()
            .unwrap()
            .component(Component::Provider833)
            .digest()
            == b.provider_833
    );
    let remaining = Arc::clone(staged.base_encoder());
    drop(staged);
    assert!(
        !has_entry(&cache.root, &paths[0])
            && !has_entry(&cache.root, &paths[1])
            && has_entry(&cache.root, &paths[2])
    );
    let with_one = registry.budget_status().unwrap().used_bytes;
    drop(remaining);
    assert!(!has_entry(&cache.root, &paths[2]));
    assert_eq!(registry.budget_status().unwrap().used_bytes, with_one - 2);
}

#[cfg(windows)]
#[test]
fn windows_bundle_partial_failure_cleans_files_and_keeps_selection() {
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let probe = SelectedRegistry::with_budget(&cache.root, 8192, 65536).unwrap();
    let probe_candidate = probe.prepare(&ids).unwrap();
    let base = probe.budget_status().unwrap().used_bytes;
    drop(probe_candidate);
    drop(probe);
    // Two 2-byte files fit, and the third must fail after partial staging.
    let registry = SelectedRegistry::with_budget(&cache.root, 8192, base + 4).unwrap();
    registry
        .activate(registry.prepare(&ids).unwrap(), 0, |_| true)
        .unwrap();
    let before = registry.budget_status().unwrap().used_bytes;
    let view = registry.view().unwrap();
    assert!(matches!(
        view.bundle().unwrap().windows_for_native(&cache.root),
        Err(RegistryError::BudgetExceeded)
    ));
    assert_eq!(registry.budget_status().unwrap().used_bytes, before);
    assert_eq!(registry.view().unwrap().revision(), 1);
    assert!(
        registry
            .view()
            .unwrap()
            .bundle()
            .unwrap()
            .component(Component::Provider833)
            .digest()
            == ids.provider_833
    );
    assert!(!fs::read_dir(&cache.root).unwrap().any(|entry| {
        entry
            .unwrap()
            .path()
            .extension()
            .is_some_and(|ext| ext == "tmp")
    }));
}

#[test]
fn bundle_switch_and_rollback_keep_retained_views_immutable() {
    let mut cache = Cache::new();
    let a = cache.fixture(1);
    let b = cache.fixture(2);
    let registry = SelectedRegistry::with_budget(&cache.root, 65536, 65536 * 3).unwrap();
    assert_eq!(
        registry.activate(registry.prepare(&a).unwrap(), 0, |_| true),
        Ok(1)
    );
    let held = registry.view().unwrap();
    assert_eq!(
        registry.activate(registry.prepare(&b).unwrap(), 1, |_| true),
        Ok(2)
    );
    assert_eq!(
        held.bundle()
            .unwrap()
            .component(Component::Provider833)
            .bytes(),
        b"a\x01"
    );
    assert_eq!(
        registry
            .view()
            .unwrap()
            .bundle()
            .unwrap()
            .component(Component::Provider833)
            .bytes(),
        b"a\x02"
    );
    assert_eq!(registry.rollback(2), Ok(3));
    assert_eq!(
        registry
            .view()
            .unwrap()
            .bundle()
            .unwrap()
            .component(Component::Provider1234)
            .bytes(),
        b"b\x01"
    );
    assert_eq!(registry.rollback(2), Err(RegistryError::Conflict));
}

#[test]
fn invalid_or_tampered_parts_cannot_change_active_bundle() {
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let registry = SelectedRegistry::with_budget(&cache.root, 65536, 65536 * 3).unwrap();
    assert_eq!(
        registry.activate(registry.prepare(&ids).unwrap(), 0, |_| true),
        Ok(1)
    );
    let mut mismatched = cache.fixture(2);
    mismatched.spam_calibration = mismatched.phishing_calibration;
    assert!(matches!(
        registry.prepare(&mismatched),
        Err(RegistryError::ValidationRejected)
    ));
    let mut bad_prompt = cache.fixture(3);
    bad_prompt.prompt_833_canonical = bad_prompt.base_encoder;
    assert!(matches!(
        registry.prepare(&bad_prompt),
        Err(RegistryError::ValidationRejected)
    ));
    let missing = cache.fixture(4);
    fs::remove_file(
        cache
            .root
            .join(format!("{}.gguf", missing.base_encoder.to_hex())),
    )
    .unwrap();
    assert!(matches!(
        registry.prepare(&missing),
        Err(RegistryError::Unavailable)
    ));
    let rejected = registry.prepare(&ids).unwrap();
    assert_eq!(
        registry.activate(rejected, 1, |_| false),
        Err(RegistryError::ValidationRejected)
    );
    let file = cache
        .root
        .join(format!("{}.gguf", ids.provider_833.to_hex()));
    fs::write(file, b"tampered").unwrap();
    assert!(matches!(
        registry.prepare(&ids),
        Err(RegistryError::IntegrityMismatch)
    ));
    assert_eq!(registry.view().unwrap().revision(), 1);
    assert_eq!(
        registry
            .view()
            .unwrap()
            .bundle()
            .unwrap()
            .component(Component::Provider833)
            .bytes(),
        b"a\x01"
    );
}

#[test]
fn wrong_registry_budget_exhaustion_and_racing_updates_are_safe() {
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let registry = Arc::new(SelectedRegistry::with_budget(&cache.root, 65536, 65536 * 4).unwrap());
    let other = SelectedRegistry::with_budget(&cache.root, 65536, 65536 * 2).unwrap();
    assert_eq!(
        other.activate(registry.prepare(&ids).unwrap(), 0, |_| true),
        Err(RegistryError::WrongRegistry)
    );
    let small = SelectedRegistry::with_budget(&cache.root, 8192, 8192).unwrap();
    assert!(matches!(
        small.prepare(&ids),
        Err(RegistryError::BudgetExceeded)
    ));
    assert_eq!(small.budget_status().unwrap().used_bytes, 0);
    let first = registry.prepare(&ids).unwrap();
    let second = registry.prepare(&ids).unwrap();
    let gate = Arc::new(Barrier::new(2));
    let workers: Vec<_> = [first, second]
        .into_iter()
        .map(|candidate| {
            let registry = registry.clone();
            let gate = gate.clone();
            thread::spawn(move || {
                registry.activate(candidate, 0, |_| {
                    gate.wait();
                    true
                })
            })
        })
        .collect();
    let outcomes: Vec<_> = workers.into_iter().map(|w| w.join().unwrap()).collect();
    assert_eq!(outcomes.iter().filter(|r| **r == Ok(1)).count(), 1);
    assert_eq!(
        outcomes
            .iter()
            .filter(|r| **r == Err(RegistryError::Conflict))
            .count(),
        1
    );
    assert_eq!(registry.view().unwrap().revision(), 1);
}

fn selection_description(ids: &SelectedIdentities) -> serde_json::Value {
    json!({
        "schema":"fdec-frozen-selected-classifier/v1", "selection_role":"validation",
        "test_inferred_rows":0, "security_encoder_input":"canonical-subject-body-2048-tokens-or-abstain/v1",
        "general":{"data_role":"validation","provisional":false,"allow_fallback":true,
            "route":{"topics":"833_step650","priority":"1234_step960","suggested_action":"1234_step960"}},
        "general_providers":{
            "833_step650":{"provider":"833_step650","test_inferred_rows":0,"inference_contract_sha256":ids.prompt_833_canonical.to_hex()},
            "1234_step960":{"provider":"1234_step960","test_inferred_rows":0,"inference_contract_sha256":ids.prompt_1234_canonical.to_hex()}},
        "security":{
            "spam":{"head":"spam","weights_sha256":ids.spam_head.to_hex(),"calibration_sha256":ids.spam_calibration.to_hex()},
            "phishing":{"head":"phishing","weights_sha256":ids.phishing_head.to_hex(),"calibration_sha256":ids.phishing_calibration.to_hex()}}
    })
}

#[test]
fn selection_description_binds_routes_contracts_and_security_files() {
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let mut value = selection_description(&ids);
    let bytes = serde_json::to_vec(&value).unwrap();
    let digest = ModelDigest(Sha256::digest(&bytes).into());
    assert_eq!(ids.verify_selection(&bytes, digest), Ok(()));
    let registry = SelectedRegistry::with_budget(&cache.root, 65536, 65536 * 2).unwrap();
    assert!(registry.prepare_verified(&ids, &bytes, digest).is_ok());
    assert!(matches!(
        registry.prepare_verified(&ids, &bytes, ids.base_encoder),
        Err(RegistryError::IntegrityMismatch)
    ));
    assert_eq!(
        ids.verify_selection(&bytes, ids.base_encoder),
        Err(RegistryError::IntegrityMismatch)
    );
    value["general"]["route"]["topics"] = json!("1234_step960");
    let changed = serde_json::to_vec(&value).unwrap();
    assert_eq!(
        ids.verify_selection(&changed, ModelDigest(Sha256::digest(&changed).into())),
        Err(RegistryError::ValidationRejected)
    );
    value["general"]["route"]["topics"] = json!("833_step650");
    value["security"]["spam"]["weights_sha256"] = json!(ids.phishing_head.to_hex());
    let changed = serde_json::to_vec(&value).unwrap();
    assert_eq!(
        ids.verify_selection(&changed, ModelDigest(Sha256::digest(&changed).into())),
        Err(RegistryError::ValidationRejected)
    );
    let duplicate = String::from_utf8(bytes)
        .unwrap()
        .replacen(
            "\"selection_role\":",
            "\"selection_role\":\"validation\",\"selection_role\":",
            1,
        )
        .into_bytes();
    assert_eq!(
        ids.verify_selection(&duplicate, ModelDigest(Sha256::digest(&duplicate).into())),
        Err(RegistryError::ValidationRejected)
    );
}

fn manifest_fixture(
    cache: &Cache,
    ids: &SelectedIdentities,
    description: &[u8],
) -> serde_json::Value {
    let paths = [
        (
            "providers/833_step650/classifier-f16.gguf",
            ids.provider_833,
            "gguf",
        ),
        (
            "providers/1234_step960/classifier-f16.gguf",
            ids.provider_1234,
            "gguf",
        ),
        ("base/base-f16.gguf", ids.base_encoder, "gguf"),
        ("runtime-contract.json", ids.prompt_833, "json"),
        (
            "security/spam/model.safetensors",
            ids.spam_head,
            "safetensors",
        ),
        (
            "security/phishing/model.safetensors",
            ids.phishing_head,
            "safetensors",
        ),
        (
            "security/spam/calibration.json",
            ids.spam_calibration,
            "json",
        ),
        (
            "security/phishing/calibration.json",
            ids.phishing_calibration,
            "json",
        ),
    ];
    let mut files: Vec<_> = paths
        .into_iter()
        .map(|(path, digest, extension)| {
            let size = fs::metadata(cache.root.join(format!("{}.{extension}", digest.to_hex())))
                .unwrap()
                .len();
            json!({"path":path,"sha256":digest.to_hex(),"size":size})
        })
        .collect();
    files.push(json!({"path":"classifier.json","sha256":format!("{:x}",Sha256::digest(description)),"size":description.len()}));
    json!({"schema":"fdec-model-candidate/v1","files":files,"hmac_sha256":"0".repeat(64),
        "public_weight_redistribution_approved":false,"context":{}})
}

struct SyntheticUse {
    public_key: [u8; 32],
    grant: Vec<u8>,
    grant_signature: [u8; 64],
    status: Vec<u8>,
    status_signature: [u8; 64],
    context: use_authority::UseContext,
}

impl SyntheticUse {
    fn new(manifest: &[u8], description: &[u8], revoked: bool) -> Self {
        use ed25519_dalek::{Signer, SigningKey};
        let key = SigningKey::from_bytes(&[7; 32]);
        let installation = "d".repeat(64);
        let grant = serde_json::to_vec(&json!({"schema":"fdec-private-use-grant/v1",
            "grant_id":"a".repeat(64),"manifest_sha256":format!("{:x}",Sha256::digest(manifest)),
            "description_sha256":format!("{:x}",Sha256::digest(description)),
            "installation_sha256":installation,"purpose":"fdfiles-private-classification/v1",
            "evidence_sha256":"e".repeat(64),"not_before":100,"not_after":200}))
        .unwrap();
        let revoked_grants = if revoked {
            vec!["a".repeat(64)]
        } else {
            vec![]
        };
        let status = serde_json::to_vec(&json!({"schema":"fdec-private-use-status/v1",
            "installation_sha256":"d".repeat(64),"revision":5,"issued_at":120,
            "expires_at":180,"revoked_grants":revoked_grants}))
        .unwrap();
        let sign = |domain: &[u8], bytes: &[u8]| {
            let mut message = domain.to_vec();
            message.extend_from_slice(bytes);
            key.sign(&message).to_bytes()
        };
        Self {
            public_key: key.verifying_key().to_bytes(),
            grant_signature: sign(b"fdec-private-use-grant/v1\0", &grant),
            status_signature: sign(b"fdec-private-use-status/v1\0", &status),
            context: use_authority::UseContext {
                manifest_digest: ModelDigest(Sha256::digest(manifest).into()),
                description_digest: ModelDigest(Sha256::digest(description).into()),
                installation_digest: ModelDigest::parse(&"d".repeat(64)).unwrap(),
                status_digest: ModelDigest(Sha256::digest(&status).into()),
                minimum_status_revision: 5,
                now_utc_seconds: 150,
                maximum_status_age_seconds: 60,
                maximum_grant_lifetime_seconds: 100,
            },
            grant,
            status,
        }
    }

    fn inputs(&self) -> use_authority::SignedUseInputs<'_> {
        use_authority::SignedUseInputs {
            issuer_public_key: &self.public_key,
            grant_bytes: &self.grant,
            grant_signature: &self.grant_signature,
            status_bytes: &self.status,
            status_signature: &self.status_signature,
            context: &self.context,
        }
    }

    fn resign(&mut self) {
        use ed25519_dalek::{Signer, SigningKey};
        let key = SigningKey::from_bytes(&[7; 32]);
        let sign = |domain: &[u8], bytes: &[u8]| {
            let mut message = domain.to_vec();
            message.extend_from_slice(bytes);
            key.sign(&message).to_bytes()
        };
        let grant: serde_json::Value = serde_json::from_slice(&self.grant).unwrap();
        let domain: &[u8] = if grant["schema"] == "fdec-private-use-grant/v2" {
            b"fdec-private-use-grant/v2\0"
        } else {
            b"fdec-private-use-grant/v1\0"
        };
        self.grant_signature = sign(domain, &self.grant);
        self.status_signature = sign(b"fdec-private-use-status/v1\0", &self.status);
        self.context.status_digest = ModelDigest(Sha256::digest(&self.status).into());
    }

    fn replace_status(&mut self, revision: u64, revoked: bool) {
        let mut status: serde_json::Value = serde_json::from_slice(&self.status).unwrap();
        status["revision"] = json!(revision);
        status["revoked_grants"] = if revoked {
            json!(["a".repeat(64)])
        } else {
            json!([])
        };
        self.status = serde_json::to_vec(&status).unwrap();
        self.resign();
    }

    fn set_languages(&mut self, languages: serde_json::Value) {
        let mut grant: serde_json::Value = serde_json::from_slice(&self.grant).unwrap();
        grant["schema"] = json!("fdec-private-use-grant/v2");
        grant["languages"] = languages;
        self.grant = serde_json::to_vec(&grant).unwrap();
        self.resign();
    }
}

#[cfg(any(target_os = "linux", windows))]
fn prepare_observed_native<'a, 'b>(
    observation: &'a manifest::PreliminaryVerifiedUse<'b>,
    _directory: &Path,
) -> Result<manifest::native_preparation::PreparedNative<'a, 'b>, RegistryError> {
    #[cfg(target_os = "linux")]
    {
        manifest::native_preparation::prepare(observation)
    }
    #[cfg(windows)]
    {
        manifest::native_preparation::prepare(observation, _directory)
    }
}

#[cfg(any(target_os = "linux", windows))]
fn prepare_opaque_native(
    candidate: &Arc<manifest::PreliminaryLanguageBoundCandidate>,
    signed: &use_authority::SignedUseInputs<'_>,
    _directory: &Path,
) -> Result<manifest::PreliminaryNativeBundle, RegistryError> {
    #[cfg(target_os = "linux")]
    {
        manifest::PreliminaryNativeBundle::prepare(candidate, signed)
    }
    #[cfg(windows)]
    {
        manifest::PreliminaryNativeBundle::prepare(candidate, signed, _directory)
    }
}

#[cfg(any(target_os = "linux", windows))]
fn prepare_profiled_native(
    candidate: &Arc<manifest::PreliminaryLanguageBoundCandidate>,
    signed: &use_authority::SignedUseInputs<'_>,
    _directory: &Path,
    profile: crate::runtime::selected::SelectedModelProfile,
) -> Result<manifest::PreliminaryNativeBundle, RegistryError> {
    #[cfg(target_os = "linux")]
    {
        manifest::PreliminaryNativeBundle::prepare_with_profile(candidate, signed, profile)
    }
    #[cfg(windows)]
    {
        manifest::PreliminaryNativeBundle::prepare_with_profile(
            candidate, signed, _directory, profile,
        )
    }
}

#[cfg(any(target_os = "linux", windows))]
#[test]
fn profiled_native_snapshots_reserve_only_exact_roles_and_release() {
    use crate::runtime::selected::SelectedModelProfile;
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let description = serde_json::to_vec(&selection_description(&ids)).unwrap();
    let manifest = serde_json::to_vec(&manifest_fixture(&cache, &ids, &description)).unwrap();
    let selection = manifest::ManifestSelection::from_manifest(
        &manifest,
        ModelDigest(Sha256::digest(&manifest).into()),
        &description,
        "und",
    )
    .unwrap();
    let registry = SelectedRegistry::with_budget(&cache.root, 65536, 65536 * 3).unwrap();
    let mut signed = SyntheticUse::new(&manifest, &description, false);
    signed.set_languages(json!(["und"]));
    let candidate = Arc::new(
        selection
            .prepare_language_bound_preliminary_use(&registry, &description, &signed.inputs())
            .unwrap(),
    );
    let baseline = registry.budget_status().unwrap().used_bytes;
    for mask in 1u8..8 {
        let profile =
            SelectedModelProfile::new(mask & 1 != 0, mask & 2 != 0, mask & 4 != 0).unwrap();
        let bundle =
            prepare_profiled_native(&candidate, &signed.inputs(), &cache.root, profile).unwrap();
        assert_eq!(
            registry.budget_status().unwrap().used_bytes,
            baseline + 2 * mask.count_ones() as usize
        );
        assert!(matches!(
            prepare_opaque_native(&candidate, &signed.inputs(), &cache.root),
            Err(RegistryError::Conflict)
        ));
        let inner = bundle.into_inner().unwrap();
        assert_eq!(inner.models.selected_833().is_some(), mask & 1 != 0);
        assert_eq!(inner.models.selected_1234().is_some(), mask & 2 != 0);
        assert_eq!(inner.models.selected_encoder().is_some(), mask & 4 != 0);
        for (model, expected) in [
            (inner.models.selected_833(), ids.provider_833),
            (inner.models.selected_1234(), ids.provider_1234),
            (inner.models.selected_encoder(), ids.base_encoder),
        ] {
            if let Some(model) = model {
                assert!(model.digest() == expected);
            }
        }
        for requested in 1u8..8 {
            let subset = SelectedModelProfile::new(
                requested & 1 != 0,
                requested & 2 != 0,
                requested & 4 != 0,
            )
            .unwrap();
            assert_eq!(inner.models.supports(subset), requested & !mask == 0);
        }
        drop(inner);
        assert_eq!(registry.budget_status().unwrap().used_bytes, baseline);
        assert!(candidate.observe_verified_use(&signed.inputs()).is_ok());
    }
    drop(candidate);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[cfg(any(target_os = "linux", windows))]
#[test]
fn profiled_candidates_verify_all_files_but_retain_only_requested_models() {
    use crate::runtime::selected::SelectedModelProfile;
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let description = serde_json::to_vec(&selection_description(&ids)).unwrap();
    let manifest = serde_json::to_vec(&manifest_fixture(&cache, &ids, &description)).unwrap();
    let selection = manifest::ManifestSelection::from_manifest(
        &manifest,
        ModelDigest(Sha256::digest(&manifest).into()),
        &description,
        "und",
    )
    .unwrap();
    let mut signed = SyntheticUse::new(&manifest, &description, false);
    signed.set_languages(json!(["und"]));
    let modes: &[bool] = if cfg!(all(target_os = "linux", target_pointer_width = "64")) {
        &[false, true]
    } else {
        &[false]
    };
    for &shared in modes {
        let registry = if shared {
            SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, 65536, 65536 * 3)
        } else {
            SelectedRegistry::with_budget(&cache.root, 65536, 65536 * 3)
        }
        .unwrap();
        let full = selection
            .prepare_language_bound_preliminary_use(&registry, &description, &signed.inputs())
            .unwrap();
        let full_bytes = registry.budget_status().unwrap().used_bytes;
        drop(full);
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
        for mask in 1u8..8 {
            let retained =
                SelectedModelProfile::new(mask & 1 != 0, mask & 2 != 0, mask & 4 != 0).unwrap();
            let candidate = Arc::new(
                selection
                    .prepare_language_bound_preliminary_use_with_profile(
                        &registry,
                        &description,
                        &signed.inputs(),
                        retained,
                    )
                    .unwrap(),
            );
            let used = registry.budget_status().unwrap().used_bytes;
            assert_eq!(used, full_bytes - 2 * (3 - mask.count_ones() as usize));
            for (index, role, expected) in [
                (0, Component::Provider833, ids.provider_833),
                (1, Component::Provider1234, ids.provider_1234),
                (2, Component::BaseEncoder, ids.base_encoder),
            ] {
                assert!(candidate.component_digest(role) == expected);
                let single = SelectedModelProfile::new(index == 0, index == 1, index == 2).unwrap();
                assert_eq!(candidate.retains_profile(single), mask & (1 << index) != 0);
            }
            assert!(candidate.observe_verified_use(&signed.inputs()).is_ok());
            for requested in 1u8..8 {
                let profile = SelectedModelProfile::new(
                    requested & 1 != 0,
                    requested & 2 != 0,
                    requested & 4 != 0,
                )
                .unwrap();
                let permitted = requested & !mask == 0;
                assert_eq!(candidate.retains_profile(profile), permitted);
                let result =
                    prepare_profiled_native(&candidate, &signed.inputs(), &cache.root, profile);
                if permitted {
                    let bundle = result.unwrap();
                    let inner = bundle.into_inner().unwrap();
                    assert_eq!(inner.models.selected_833().is_some(), requested & 1 != 0);
                    assert_eq!(inner.models.selected_1234().is_some(), requested & 2 != 0);
                    assert_eq!(
                        inner.models.selected_encoder().is_some(),
                        requested & 4 != 0
                    );
                    drop(inner);
                } else {
                    assert!(matches!(result, Err(RegistryError::Unavailable)));
                }
                assert_eq!(registry.budget_status().unwrap().used_bytes, used);
            }
            drop(candidate);
            assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
        }
    }
}

#[cfg(any(target_os = "linux", windows))]
#[test]
fn omitted_models_are_stream_checked_and_failures_release_candidate_budget() {
    use crate::runtime::selected::SelectedModelProfile;
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let description = serde_json::to_vec(&selection_description(&ids)).unwrap();
    let manifest = serde_json::to_vec(&manifest_fixture(&cache, &ids, &description)).unwrap();
    let selection = manifest::ManifestSelection::from_manifest(
        &manifest,
        ModelDigest(Sha256::digest(&manifest).into()),
        &description,
        "und",
    )
    .unwrap();
    let mut signed = SyntheticUse::new(&manifest, &description, false);
    signed.set_languages(json!(["und"]));
    let one = SelectedModelProfile::new(true, false, false).unwrap();
    let registry = SelectedRegistry::with_budget(&cache.root, 8192, 65536).unwrap();
    let omitted = cache
        .root
        .join(format!("{}.gguf", ids.provider_1234.to_hex()));
    fs::write(&omitted, b"xx").unwrap();
    assert!(matches!(
        selection.prepare_language_bound_preliminary_use_with_profile(
            &registry,
            &description,
            &signed.inputs(),
            one,
        ),
        Err(RegistryError::IntegrityMismatch)
    ));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    fs::write(&omitted, b"longer").unwrap();
    assert!(matches!(
        selection.prepare_language_bound_preliminary_use_with_profile(
            &registry,
            &description,
            &signed.inputs(),
            one,
        ),
        Err(RegistryError::ValidationRejected)
    ));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    fs::write(&omitted, vec![b'x'; 8193]).unwrap();
    assert!(matches!(
        selection.prepare_language_bound_preliminary_use_with_profile(
            &registry,
            &description,
            &signed.inputs(),
            one,
        ),
        Err(RegistryError::TooLarge)
    ));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    fs::write(&omitted, b"b\x01").unwrap();
    #[cfg(target_os = "linux")]
    {
        use std::os::unix::fs::symlink;
        fs::remove_file(&omitted).unwrap();
        symlink(
            cache
                .root
                .join(format!("{}.gguf", ids.provider_833.to_hex())),
            &omitted,
        )
        .unwrap();
        assert!(
            selection
                .prepare_language_bound_preliminary_use_with_profile(
                    &registry,
                    &description,
                    &signed.inputs(),
                    one,
                )
                .is_err()
        );
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
        fs::remove_file(&omitted).unwrap();
        fs::write(&omitted, b"b\x01").unwrap();
    }
    let small = SelectedRegistry::with_budget(&cache.root, 8192, 8192).unwrap();
    assert!(matches!(
        selection.prepare_language_bound_preliminary_use_with_profile(
            &small,
            &description,
            &signed.inputs(),
            one,
        ),
        Err(RegistryError::BudgetExceeded)
    ));
    assert_eq!(small.budget_status().unwrap().used_bytes, 0);
    signed.replace_status(6, true);
    assert!(
        selection
            .prepare_language_bound_preliminary_use_with_profile(
                &registry,
                &description,
                &signed.inputs(),
                one,
            )
            .is_err()
    );
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[cfg(all(target_os = "linux", target_pointer_width = "64"))]
#[test]
fn shared_linux_selected_snapshots_cover_every_profile_without_extra_budget() {
    use crate::runtime::selected::SelectedModelProfile;
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let description = serde_json::to_vec(&selection_description(&ids)).unwrap();
    let manifest = serde_json::to_vec(&manifest_fixture(&cache, &ids, &description)).unwrap();
    let selection = manifest::ManifestSelection::from_manifest(
        &manifest,
        ModelDigest(Sha256::digest(&manifest).into()),
        &description,
        "und",
    )
    .unwrap();
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, 65536, 65536 * 3).unwrap();
    let raw = registry.prepare(&ids).unwrap();
    for (role, expected) in [
        (Component::Provider833, &b"a\x01"[..]),
        (Component::Provider1234, &b"b\x01"[..]),
        (Component::BaseEncoder, &b"c\x01"[..]),
    ] {
        let component = raw.bundle.component(role);
        assert_eq!(component.bytes(), expected);
        let protected = component.seal_for_native().unwrap();
        assert_eq!(fs::read(protected.path()).unwrap(), expected);
    }
    drop(raw);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    let mut signed = SyntheticUse::new(&manifest, &description, false);
    signed.set_languages(json!(["und"]));
    let candidate = Arc::new(
        selection
            .prepare_language_bound_preliminary_use(&registry, &description, &signed.inputs())
            .unwrap(),
    );
    let baseline = registry.budget_status().unwrap().used_bytes;
    for mask in 1u8..8 {
        let profile =
            SelectedModelProfile::new(mask & 1 != 0, mask & 2 != 0, mask & 4 != 0).unwrap();
        let bundle =
            prepare_profiled_native(&candidate, &signed.inputs(), &cache.root, profile).unwrap();
        assert_eq!(registry.budget_status().unwrap().used_bytes, baseline);
        let inner = bundle.into_inner().unwrap();
        for (model, expected) in [
            (inner.models.selected_833(), ids.provider_833),
            (inner.models.selected_1234(), ids.provider_1234),
            (inner.models.selected_encoder(), ids.base_encoder),
        ] {
            if let Some(model) = model {
                assert!(model.digest() == expected);
            }
        }
        assert_eq!(inner.models.selected_833().is_some(), mask & 1 != 0);
        assert_eq!(inner.models.selected_1234().is_some(), mask & 2 != 0);
        assert_eq!(inner.models.selected_encoder().is_some(), mask & 4 != 0);
        drop(inner);
        assert_eq!(registry.budget_status().unwrap().used_bytes, baseline);
    }
    drop(candidate);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[cfg(any(target_os = "linux", windows))]
#[test]
fn profiled_native_snapshot_failure_rolls_back_partial_reservations() {
    use crate::runtime::selected::SelectedModelProfile;
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let description = serde_json::to_vec(&selection_description(&ids)).unwrap();
    let manifest = serde_json::to_vec(&manifest_fixture(&cache, &ids, &description)).unwrap();
    let selection = manifest::ManifestSelection::from_manifest(
        &manifest,
        ModelDigest(Sha256::digest(&manifest).into()),
        &description,
        "und",
    )
    .unwrap();
    let mut signed = SyntheticUse::new(&manifest, &description, false);
    signed.set_languages(json!(["und"]));
    let probe = SelectedRegistry::with_budget(&cache.root, 65536, 65536 * 3).unwrap();
    let held = selection
        .prepare_language_bound_preliminary_use(&probe, &description, &signed.inputs())
        .unwrap();
    let baseline = probe.budget_status().unwrap().used_bytes;
    drop(held);
    drop(probe);
    let registry = SelectedRegistry::with_budget(&cache.root, 8192, baseline + 2).unwrap();
    let candidate = Arc::new(
        selection
            .prepare_language_bound_preliminary_use(&registry, &description, &signed.inputs())
            .unwrap(),
    );
    let both = SelectedModelProfile::new(true, true, false).unwrap();
    assert!(matches!(
        prepare_profiled_native(&candidate, &signed.inputs(), &cache.root, both),
        Err(RegistryError::BudgetExceeded)
    ));
    assert_eq!(registry.budget_status().unwrap().used_bytes, baseline);
    let one = SelectedModelProfile::new(false, true, false).unwrap();
    let retry = prepare_profiled_native(&candidate, &signed.inputs(), &cache.root, one).unwrap();
    assert_eq!(registry.budget_status().unwrap().used_bytes, baseline + 2);
    drop(retry);
    drop(candidate);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[cfg(any(target_os = "linux", windows))]
#[test]
fn opaque_native_bundle_retains_candidate_limits_concurrency_and_rechecks_status() {
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let description = serde_json::to_vec(&selection_description(&ids)).unwrap();
    let manifest = serde_json::to_vec(&manifest_fixture(&cache, &ids, &description)).unwrap();
    let selection = manifest::ManifestSelection::from_manifest(
        &manifest,
        ModelDigest(Sha256::digest(&manifest).into()),
        &description,
        "und",
    )
    .unwrap();
    let registry = SelectedRegistry::with_budget(&cache.root, 65536, 65536 * 3).unwrap();
    let mut signed = SyntheticUse::new(&manifest, &description, false);
    signed.set_languages(json!(["und"]));
    let candidate = Arc::new(
        selection
            .prepare_language_bound_preliminary_use(&registry, &description, &signed.inputs())
            .unwrap(),
    );
    let before = registry.budget_status().unwrap().used_bytes;

    // A failed observation releases the candidate's preparation slot.
    signed.replace_status(6, true);
    assert!(prepare_opaque_native(&candidate, &signed.inputs(), &cache.root).is_err());
    assert_eq!(registry.budget_status().unwrap().used_bytes, before);
    signed.replace_status(7, false);
    let bundle = prepare_opaque_native(&candidate, &signed.inputs(), &cache.root).unwrap();
    assert_eq!(registry.budget_status().unwrap().used_bytes, before + 6);
    assert!(matches!(
        prepare_opaque_native(&candidate, &signed.inputs(), &cache.root),
        Err(RegistryError::Conflict)
    ));
    thread::scope(|scope| {
        scope
            .spawn(|| {
                assert!(matches!(
                    prepare_opaque_native(&candidate, &signed.inputs(), &cache.root),
                    Err(RegistryError::Conflict)
                ));
            })
            .join()
            .unwrap();
    });
    let checked = bundle.recheck(&signed.inputs()).unwrap();
    assert_eq!(checked.status_revision(), 7);
    assert!(checked.candidate().component_digest(Component::Provider833) == ids.provider_833);
    signed.replace_status(8, false);
    assert_eq!(
        bundle.recheck(&signed.inputs()).unwrap().status_revision(),
        8
    );
    let mut other_grant = SyntheticUse::new(&manifest, &description, false);
    other_grant.set_languages(json!(["und"]));
    let mut changed: serde_json::Value = serde_json::from_slice(&other_grant.grant).unwrap();
    changed["grant_id"] = json!("b".repeat(64));
    other_grant.grant = serde_json::to_vec(&changed).unwrap();
    other_grant.resign();
    assert!(other_grant.inputs().verify_language("und").is_ok());
    assert!(matches!(
        bundle.recheck(&other_grant.inputs()),
        Err(RegistryError::IntegrityMismatch)
    ));
    signed.replace_status(9, true);
    assert!(bundle.recheck(&signed.inputs()).is_err());

    drop(bundle);
    assert_eq!(registry.budget_status().unwrap().used_bytes, before);
    signed.replace_status(10, false);
    let start = Barrier::new(3);
    let (sender, receiver) = std::sync::mpsc::channel();
    thread::scope(|scope| {
        let mut releases = Vec::new();
        for _ in 0..2 {
            let sender = sender.clone();
            let candidate = &candidate;
            let signed = &signed;
            let root = &cache.root;
            let start = &start;
            let (release, released) = std::sync::mpsc::channel();
            releases.push(release);
            scope.spawn(move || {
                start.wait();
                let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
                    prepare_opaque_native(candidate, &signed.inputs(), root)
                }));
                let outcome = match &result {
                    Ok(Ok(_)) => Ok(true),
                    Ok(Err(RegistryError::Conflict)) => Ok(false),
                    _ => Err(()),
                };
                let _ = sender.send(outcome);
                let _ = released.recv_timeout(std::time::Duration::from_secs(30));
                drop(result);
            });
        }
        start.wait();
        let first = receiver.recv_timeout(std::time::Duration::from_secs(30));
        let second = receiver.recv_timeout(std::time::Duration::from_secs(30));
        for release in releases {
            let _ = release.send(());
        }
        assert_ne!(first.unwrap().unwrap(), second.unwrap().unwrap());
    });
    assert_eq!(registry.budget_status().unwrap().used_bytes, before);
    let bundle = prepare_opaque_native(&candidate, &signed.inputs(), &cache.root).unwrap();

    let weak = Arc::downgrade(&candidate);
    drop(candidate);
    assert!(weak.upgrade().is_some());
    drop(bundle);
    assert!(weak.upgrade().is_none());
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    assert_eq!(registry.view().unwrap().revision(), 0);
}

#[cfg(any(target_os = "linux", windows))]
#[test]
fn native_transfer_rechecks_the_retained_candidate_before_consuming() {
    use ed25519_dalek::{Signer, SigningKey};
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let description = serde_json::to_vec(&selection_description(&ids)).unwrap();
    let manifest = serde_json::to_vec(&manifest_fixture(&cache, &ids, &description)).unwrap();
    let selection = manifest::ManifestSelection::from_manifest(
        &manifest,
        ModelDigest(Sha256::digest(&manifest).into()),
        &description,
        "und",
    )
    .unwrap();
    let registry = SelectedRegistry::with_budget(&cache.root, 65536, 65536 * 3).unwrap();
    let mut signed = SyntheticUse::new(&manifest, &description, false);
    signed.set_languages(json!(["und"]));
    let candidate = Arc::new(
        selection
            .prepare_language_bound_preliminary_use(&registry, &description, &signed.inputs())
            .unwrap(),
    );
    let baseline = registry.budget_status().unwrap().used_bytes;

    for failure in [
        "issuer",
        "grant",
        "v1",
        "manifest",
        "description",
        "installation",
        "expired",
        "revoked",
        "floor",
        "signature",
    ] {
        let bundle = prepare_opaque_native(&candidate, &signed.inputs(), &cache.root).unwrap();
        let mut bad = SyntheticUse::new(&manifest, &description, false);
        if failure != "v1" {
            bad.set_languages(json!(["und"]));
        }
        match failure {
            "issuer" => {
                let key = SigningKey::from_bytes(&[8; 32]);
                let sign = |domain: &[u8], bytes: &[u8]| {
                    let mut message = domain.to_vec();
                    message.extend_from_slice(bytes);
                    key.sign(&message).to_bytes()
                };
                bad.public_key = key.verifying_key().to_bytes();
                bad.grant_signature = sign(b"fdec-private-use-grant/v2\0", &bad.grant);
                bad.status_signature = sign(b"fdec-private-use-status/v1\0", &bad.status);
                assert!(bad.inputs().verify_language("und").is_ok());
            }
            "grant" => {
                let mut grant: serde_json::Value = serde_json::from_slice(&bad.grant).unwrap();
                grant["grant_id"] = json!("b".repeat(64));
                bad.grant = serde_json::to_vec(&grant).unwrap();
                bad.resign();
                assert!(bad.inputs().verify_language("und").is_ok());
            }
            "v1" => assert!(bad.inputs().verify().is_ok()),
            "manifest" => {
                bad.context.manifest_digest = ModelDigest::parse(&"c".repeat(64)).unwrap()
            }
            "description" => {
                bad.context.description_digest = ModelDigest::parse(&"c".repeat(64)).unwrap()
            }
            "installation" => {
                bad.context.installation_digest = ModelDigest::parse(&"c".repeat(64)).unwrap()
            }
            "expired" => bad.context.now_utc_seconds = 180,
            "revoked" => bad.replace_status(6, true),
            "floor" => bad.context.minimum_status_revision = 6,
            "signature" => bad.status_signature = [0; 64],
            _ => unreachable!(),
        }
        assert!(
            bundle.into_rechecked_transfer(&bad.inputs()).is_err(),
            "{failure}"
        );
        assert_eq!(
            registry.budget_status().unwrap().used_bytes,
            baseline,
            "{failure}"
        );
    }

    let bundle = prepare_opaque_native(&candidate, &signed.inputs(), &cache.root).unwrap();
    signed.replace_status(6, false);
    let mut transfer = bundle.into_rechecked_transfer(&signed.inputs()).unwrap();
    assert!(matches!(
        prepare_opaque_native(&candidate, &signed.inputs(), &cache.root),
        Err(RegistryError::Conflict)
    ));
    assert_eq!(
        transfer.recheck(&signed.inputs()).unwrap().status_revision,
        6
    );
    signed.replace_status(7, false);
    assert_eq!(
        transfer.recheck(&signed.inputs()).unwrap().status_revision,
        7
    );
    signed.replace_status(8, true);
    assert!(transfer.recheck(&signed.inputs()).is_err());
    assert!(transfer.observation().is_err());
    signed.replace_status(9, false);
    assert_eq!(
        transfer.recheck(&signed.inputs()).unwrap().status_revision,
        9
    );
    signed.replace_status(10, false);
    let status10_digest = ModelDigest(Sha256::digest(&signed.status).into());
    assert_eq!(
        transfer.recheck(&signed.inputs()).unwrap().status_revision,
        10
    );
    let observation = transfer.observation().unwrap();
    assert_eq!(observation.status_revision, 10);
    assert_eq!(observation.grant_window, (100, 200));
    assert_eq!(observation.status_window, (120, 180));
    assert_eq!(observation.checked_at, 150);
    let expected = crate::runtime::selected::SelectedExecutionBinding::from_observation(
        &candidate.observe_verified_use(&signed.inputs()).unwrap(),
    );
    assert!(observation.binding.matches(&expected));
    assert!(observation.status_digest == status10_digest);
    signed.replace_status(11, true);
    assert!(transfer.recheck(&signed.inputs()).is_err());
    assert!(transfer.observation().is_err());
    signed.replace_status(12, false);
    assert_eq!(
        transfer.recheck(&signed.inputs()).unwrap().status_revision,
        12
    );
    let retained = Arc::downgrade(&candidate);
    drop(candidate);
    assert!(retained.upgrade().is_some());
    assert_eq!(
        transfer.recheck(&signed.inputs()).unwrap().status_revision,
        12
    );
    drop(transfer);
    assert!(retained.upgrade().is_none());
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[cfg(any(target_os = "linux", windows))]
#[test]
fn transferred_slot_stays_reserved_until_last_retained_lease_is_dropped() {
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let description = serde_json::to_vec(&selection_description(&ids)).unwrap();
    let manifest = serde_json::to_vec(&manifest_fixture(&cache, &ids, &description)).unwrap();
    let selection = manifest::ManifestSelection::from_manifest(
        &manifest,
        ModelDigest(Sha256::digest(&manifest).into()),
        &description,
        "und",
    )
    .unwrap();
    let registry = SelectedRegistry::with_budget(&cache.root, 65536, 65536 * 3).unwrap();
    let mut signed = SyntheticUse::new(&manifest, &description, false);
    signed.set_languages(json!(["und"]));
    let candidate = Arc::new(
        selection
            .prepare_language_bound_preliminary_use(&registry, &description, &signed.inputs())
            .unwrap(),
    );
    let inner = prepare_opaque_native(&candidate, &signed.inputs(), &cache.root)
        .unwrap()
        .into_inner()
        .unwrap();
    let lease = Arc::clone(&inner.slot);
    let last = Arc::clone(&lease);
    drop(inner);
    assert!(matches!(
        prepare_opaque_native(&candidate, &signed.inputs(), &cache.root),
        Err(RegistryError::Conflict)
    ));
    drop(lease);
    assert!(matches!(
        prepare_opaque_native(&candidate, &signed.inputs(), &cache.root),
        Err(RegistryError::Conflict)
    ));
    drop(last);
    let retry = prepare_opaque_native(&candidate, &signed.inputs(), &cache.root).unwrap();
    drop(retry);
    drop(candidate);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[cfg(any(target_os = "linux", windows))]
#[test]
fn observed_native_preparation_keeps_exact_roles_and_retained_leases() {
    use crate::schema::calibration::{Abstention, Decision};
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let description = serde_json::to_vec(&selection_description(&ids)).unwrap();
    let manifest = serde_json::to_vec(&manifest_fixture(&cache, &ids, &description)).unwrap();
    let selection = manifest::ManifestSelection::from_manifest(
        &manifest,
        ModelDigest(Sha256::digest(&manifest).into()),
        &description,
        "und",
    )
    .unwrap();
    let registry = SelectedRegistry::with_budget(&cache.root, 65536, 65536 * 3).unwrap();
    let mut signed = SyntheticUse::new(&manifest, &description, false);
    signed.set_languages(json!(["und"]));
    let candidate = selection
        .prepare_language_bound_preliminary_use(&registry, &description, &signed.inputs())
        .unwrap();
    let observation = candidate.observe_verified_use(&signed.inputs()).unwrap();
    let before = registry.budget_status().unwrap().used_bytes;
    let prepared = prepare_observed_native(&observation, &cache.root).unwrap();
    assert!(std::ptr::eq(prepared.observation, &observation));
    assert!(prepared.models.provider_833().digest() == ids.provider_833);
    assert!(prepared.models.provider_1234().digest() == ids.provider_1234);
    assert!(prepared.models.base_encoder().digest() == ids.base_encoder);
    assert_eq!(registry.budget_status().unwrap().used_bytes, before + 6);
    let spam = prepared.spam_head.score(&[0.0; 1024]).unwrap();
    let phishing = prepared.phishing_head.score(&[0.0; 1024]).unwrap();
    assert_eq!(
        prepared.spam_calibration.decide("und", Some(&spam)),
        Decision::Flagged
    );
    assert_eq!(
        prepared.phishing_calibration.decide("und", Some(&phishing)),
        Decision::Clear
    );
    assert_eq!(
        prepared.spam_calibration.decide("und", Some(&phishing)),
        Decision::Abstained(Abstention::Unsupported)
    );
    // Both independently parsed descriptors remain tied to the same snapshot.
    assert!(!Arc::ptr_eq(&prepared.prompt_833, &prepared.prompt_1234));
    fs::write(
        cache
            .root
            .join(format!("{}.gguf", ids.provider_833.to_hex())),
        b"changed cache",
    )
    .unwrap();
    #[cfg(target_os = "linux")]
    assert_eq!(
        fs::read(prepared.models.provider_833().path()).unwrap(),
        b"a\x01"
    );
    #[cfg(windows)]
    assert!(fs::File::open(&prepared.models.provider_833().path).is_err());
    let remaining = Arc::clone(prepared.models.base_encoder());
    drop(prepared);
    assert_eq!(registry.budget_status().unwrap().used_bytes, before + 2);
    #[cfg(target_os = "linux")]
    assert_eq!(fs::read(remaining.path()).unwrap(), b"c\x01");
    drop(remaining);
    assert_eq!(registry.budget_status().unwrap().used_bytes, before);
    assert_eq!(registry.view().unwrap().revision(), 0);
    signed.replace_status(6, true);
    assert!(candidate.observe_verified_use(&signed.inputs()).is_err());
    // An old observation remains only an old observation. Preparation from
    // it must never be treated as proof that the current status allows use.
    let stale = prepare_observed_native(&observation, &cache.root).unwrap();
    drop(stale);
    assert_eq!(registry.budget_status().unwrap().used_bytes, before);
    drop(candidate);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[cfg(any(target_os = "linux", windows))]
#[test]
fn observed_native_preparation_cleans_partial_staging_on_budget_failure() {
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let description = serde_json::to_vec(&selection_description(&ids)).unwrap();
    let manifest = serde_json::to_vec(&manifest_fixture(&cache, &ids, &description)).unwrap();
    let selection = manifest::ManifestSelection::from_manifest(
        &manifest,
        ModelDigest(Sha256::digest(&manifest).into()),
        &description,
        "und",
    )
    .unwrap();
    let mut signed = SyntheticUse::new(&manifest, &description, false);
    signed.set_languages(json!(["und"]));
    let probe = SelectedRegistry::with_budget(&cache.root, 65536, 65536 * 3).unwrap();
    let held = selection
        .prepare_language_bound_preliminary_use(&probe, &description, &signed.inputs())
        .unwrap();
    let baseline = probe.budget_status().unwrap().used_bytes;
    drop(held);
    drop(probe);
    for extra in [2, 4] {
        let registry = SelectedRegistry::with_budget(&cache.root, 8192, baseline + extra).unwrap();
        let candidate = selection
            .prepare_language_bound_preliminary_use(&registry, &description, &signed.inputs())
            .unwrap();
        let observation = candidate.observe_verified_use(&signed.inputs()).unwrap();
        let before = registry.budget_status().unwrap().used_bytes;
        assert!(matches!(
            prepare_observed_native(&observation, &cache.root),
            Err(RegistryError::BudgetExceeded)
        ));
        assert_eq!(registry.budget_status().unwrap().used_bytes, before);
        let candidate = Arc::new(candidate);
        assert!(matches!(
            prepare_opaque_native(&candidate, &signed.inputs(), &cache.root),
            Err(RegistryError::BudgetExceeded)
        ));
        assert_eq!(registry.budget_status().unwrap().used_bytes, before);
        assert!(matches!(
            prepare_opaque_native(&candidate, &signed.inputs(), &cache.root),
            Err(RegistryError::BudgetExceeded)
        ));
        assert_eq!(registry.budget_status().unwrap().used_bytes, before);
        assert_eq!(registry.view().unwrap().revision(), 0);
        #[cfg(windows)]
        assert!(!fs::read_dir(&cache.root).unwrap().any(|entry| {
            entry
                .unwrap()
                .path()
                .extension()
                .is_some_and(|ext| ext == "tmp")
        }));
    }
}

#[test]
fn language_bound_candidate_rechecks_held_snapshot_and_never_accepts_v1() {
    use super::manifest::ManifestSelection;
    use crate::schema::calibration::{Abstention, Decision};
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let description = serde_json::to_vec(&selection_description(&ids)).unwrap();
    let manifest = serde_json::to_vec(&manifest_fixture(&cache, &ids, &description)).unwrap();
    let select = |language| {
        ManifestSelection::from_manifest(
            &manifest,
            ModelDigest(Sha256::digest(&manifest).into()),
            &description,
            language,
        )
        .unwrap()
    };
    let registry = SelectedRegistry::with_budget(&cache.root, 65536, 65536 * 3).unwrap();
    let v1 = SyntheticUse::new(&manifest, &description, false);
    assert!(
        select("und")
            .prepare_language_bound_preliminary_use(&registry, &description, &v1.inputs())
            .is_err()
    );
    let mut signed = SyntheticUse::new(&manifest, &description, false);
    signed.set_languages(json!(["de", "und"]));
    assert!(
        select("en")
            .prepare_language_bound_preliminary_use(&registry, &description, &signed.inputs())
            .is_err()
    );
    // A grant's language list is not proof of calibration support. This
    // fixture only has an `und` band, so an allowed `en` still abstains.
    let mut english = SyntheticUse::new(&manifest, &description, false);
    english.set_languages(json!(["en"]));
    let unsupported = select("en")
        .prepare_language_bound_preliminary_use(&registry, &description, &english.inputs())
        .unwrap();
    assert_eq!(unsupported.language(), "en");
    let head_bytes = fs::read(
        cache
            .root
            .join(format!("{}.safetensors", ids.spam_head.to_hex())),
    )
    .unwrap();
    let calibration_bytes = fs::read(
        cache
            .root
            .join(format!("{}.json", ids.spam_calibration.to_hex())),
    )
    .unwrap();
    let head = SecurityHead::from_safetensors(&head_bytes, &ids.spam_head.to_hex()).unwrap();
    let calibration = SecurityCalibration::from_json(
        &calibration_bytes,
        &ids.spam_calibration.to_hex(),
        &head,
        Specialist::Spam,
        unsupported.language(),
    )
    .unwrap();
    let score = head.score(&[0.0; 1024]).unwrap();
    assert_eq!(
        calibration.decide("en", Some(&score)),
        Decision::Abstained(Abstention::Unsupported)
    );
    drop(unsupported);
    let german = select("de")
        .prepare_language_bound_preliminary_use(&registry, &description, &signed.inputs())
        .unwrap();
    {
        let german_observation = german.observe_verified_use(&signed.inputs()).unwrap();
        assert_eq!(german_observation.language(), "de");
        assert!(std::ptr::eq(german_observation.candidate(), &german));
    }
    drop(german);
    let candidate = select("und")
        .prepare_language_bound_preliminary_use(&registry, &description, &signed.inputs())
        .unwrap();
    assert_eq!(candidate.language(), "und");
    assert!(candidate.component_digest(Component::Provider833) == ids.provider_833);
    assert_eq!(candidate.recheck(&signed.inputs()), Ok(()));
    {
        let observation = candidate.observe_verified_use(&signed.inputs()).unwrap();
        assert!(std::ptr::eq(observation.candidate(), &candidate));
        assert_eq!(observation.language(), "und");
        assert!(observation.grant_id() == ModelDigest::parse(&"a".repeat(64)).unwrap());
        assert!(observation.grant_digest() == ModelDigest(Sha256::digest(&signed.grant).into()));
        assert!(observation.evidence_digest() == ModelDigest::parse(&"e".repeat(64)).unwrap());
        assert!(observation.status_digest() == signed.context.status_digest);
        assert!(observation.manifest_digest() == signed.context.manifest_digest);
        assert!(observation.description_digest() == signed.context.description_digest);
        assert!(observation.installation_digest() == signed.context.installation_digest);
        assert_eq!(observation.issuer_public_key(), &signed.public_key);
        assert_eq!(observation.status_revision(), 5);
        assert_eq!(observation.grant_window(), (100, 200));
        assert_eq!(observation.status_window(), (120, 180));
        assert_eq!(observation.checked_at(), 150);
    }
    assert!(candidate.recheck(&v1.inputs()).is_err());
    assert!(candidate.observe_verified_use(&v1.inputs()).is_err());
    assert!(registry.view().unwrap().bundle().is_none());

    let mut changed = SyntheticUse::new(&manifest, &description, false);
    changed.set_languages(json!(["und"]));
    assert_eq!(
        candidate.recheck(&changed.inputs()),
        Err(RegistryError::IntegrityMismatch)
    );
    // A different, validly signed grant ID must not replace the retained
    // grant even if that different ID is not in the current revocation list.
    let mut switched_id = SyntheticUse::new(&manifest, &description, false);
    switched_id.set_languages(json!(["de", "und"]));
    let mut switched: serde_json::Value = serde_json::from_slice(&switched_id.grant).unwrap();
    switched["grant_id"] = json!("b".repeat(64));
    switched_id.grant = serde_json::to_vec(&switched).unwrap();
    switched_id.replace_status(6, true);
    assert_eq!(switched_id.inputs().verify_language("und"), Ok(()));
    assert!(matches!(
        candidate.observe_verified_use(&switched_id.inputs()),
        Err(RegistryError::IntegrityMismatch)
    ));
    signed.replace_status(6, false);
    signed.context.minimum_status_revision = 6;
    assert_eq!(candidate.recheck(&signed.inputs()), Ok(()));
    assert_eq!(
        candidate
            .observe_verified_use(&signed.inputs())
            .unwrap()
            .status_revision(),
        6
    );
    signed.context.minimum_status_revision = 7;
    assert!(candidate.recheck(&signed.inputs()).is_err());
    signed.replace_status(7, true);
    assert!(candidate.recheck(&signed.inputs()).is_err());
    assert!(candidate.observe_verified_use(&signed.inputs()).is_err());
    signed.replace_status(8, false);
    signed.context.minimum_status_revision = 8;
    signed.context.now_utc_seconds = 180;
    assert!(candidate.recheck(&signed.inputs()).is_err());
    signed.context.now_utc_seconds = 150;
    signed.context.installation_digest = ids.base_encoder;
    assert_eq!(
        candidate.recheck(&signed.inputs()),
        Err(RegistryError::IntegrityMismatch)
    );
    drop(candidate);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[test]
fn bound_preliminary_candidate_retains_snapshot_and_rechecks_same_grant() {
    use super::manifest::ManifestSelection;
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let description = serde_json::to_vec(&selection_description(&ids)).unwrap();
    let manifest = serde_json::to_vec(&manifest_fixture(&cache, &ids, &description)).unwrap();
    let selected = ManifestSelection::from_manifest(
        &manifest,
        ModelDigest(Sha256::digest(&manifest).into()),
        &description,
        "und",
    )
    .unwrap();
    let registry = SelectedRegistry::with_budget(&cache.root, 65536, 65536 * 3).unwrap();
    let initial = SyntheticUse::new(&manifest, &description, false);
    let bound = selected
        .prepare_bound_preliminary_use(&registry, &description, &initial.inputs())
        .unwrap();
    assert_eq!(bound.language(), "und");
    assert!(bound.component_digest(Component::Provider833) == ids.provider_833);
    assert_eq!(bound.recheck(&initial.inputs()), Ok(()));
    assert_eq!(registry.view().unwrap().revision(), 0);
    assert!(registry.view().unwrap().bundle().is_none());

    let mut later = SyntheticUse::new(&manifest, &description, false);
    later.replace_status(6, false);
    later.context.minimum_status_revision = 6;
    assert_eq!(bound.recheck(&later.inputs()), Ok(()));
    let mut stale = SyntheticUse::new(&manifest, &description, false);
    stale.context.minimum_status_revision = 6;
    assert!(bound.recheck(&stale.inputs()).is_err());
    later.replace_status(7, true);
    later.context.minimum_status_revision = 7;
    assert!(bound.recheck(&later.inputs()).is_err());

    let mut changed_grant = SyntheticUse::new(&manifest, &description, false);
    let mut grant: serde_json::Value = serde_json::from_slice(&changed_grant.grant).unwrap();
    grant["evidence_sha256"] = json!("f".repeat(64));
    changed_grant.grant = serde_json::to_vec(&grant).unwrap();
    changed_grant.resign();
    assert_eq!(changed_grant.inputs().verify(), Ok(()));
    assert_eq!(
        bound.recheck(&changed_grant.inputs()),
        Err(RegistryError::IntegrityMismatch)
    );
    let mut wrong_installation = SyntheticUse::new(&manifest, &description, false);
    wrong_installation.context.installation_digest = ids.base_encoder;
    assert_eq!(
        bound.recheck(&wrong_installation.inputs()),
        Err(RegistryError::IntegrityMismatch)
    );
    let other_key = ed25519_dalek::SigningKey::from_bytes(&[8; 32])
        .verifying_key()
        .to_bytes();
    let mut wrong_issuer = initial.inputs();
    wrong_issuer.issuer_public_key = &other_key;
    assert_eq!(
        bound.recheck(&wrong_issuer),
        Err(RegistryError::IntegrityMismatch)
    );
    let mut invalid_signature = initial.status_signature;
    invalid_signature[0] ^= 1;
    let mut invalid_status = initial.inputs();
    invalid_status.status_signature = &invalid_signature;
    assert!(bound.recheck(&invalid_status).is_err());
    let oversized_grant = vec![b'x'; 4097];
    let mut oversized = initial.inputs();
    oversized.grant_bytes = &oversized_grant;
    assert_eq!(
        bound.recheck(&oversized),
        Err(RegistryError::ValidationRejected)
    );

    // Replacing a cache source cannot mutate the already retained snapshot.
    fs::write(
        cache
            .root
            .join(format!("{}.gguf", ids.provider_833.to_hex())),
        b"tampered",
    )
    .unwrap();
    assert!(bound.component_digest(Component::Provider833) == ids.provider_833);
    assert_eq!(bound.recheck(&initial.inputs()), Ok(()));
    assert!(
        selected
            .prepare_bound_preliminary_use(&registry, &description, &initial.inputs())
            .is_err()
    );
    drop(bound);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    assert_eq!(registry.view().unwrap().revision(), 0);
}

#[test]
fn preliminary_use_binds_exact_manifest_and_rejects_stale_or_changed_inputs() {
    use super::manifest::ManifestSelection;
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let description = serde_json::to_vec(&selection_description(&ids)).unwrap();
    let manifest = manifest_fixture(&cache, &ids, &description);
    let bytes = serde_json::to_vec(&manifest).unwrap();
    let selected = ManifestSelection::from_manifest(
        &bytes,
        ModelDigest(Sha256::digest(&bytes).into()),
        &description,
        "und",
    )
    .unwrap();
    let mut changed_manifest = manifest.clone();
    changed_manifest["context"]["variant"] = json!(1);
    let other_bytes = serde_json::to_vec(&changed_manifest).unwrap();
    let other = ManifestSelection::from_manifest(
        &other_bytes,
        ModelDigest(Sha256::digest(&other_bytes).into()),
        &description,
        "und",
    )
    .unwrap();
    let registry = SelectedRegistry::with_budget(&cache.root, 65536, 65536 * 3).unwrap();
    let mut signed = SyntheticUse::new(&bytes, &description, false);

    let candidate = selected
        .prepare_with_preliminary_use(&registry, &description, &signed.inputs())
        .unwrap();
    assert!(registry.view().unwrap().bundle().is_none());
    assert_eq!(registry.view().unwrap().revision(), 0);
    drop(candidate);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    assert!(matches!(
        other.prepare_with_preliminary_use(&registry, &description, &signed.inputs()),
        Err(RegistryError::IntegrityMismatch)
    ));
    assert!(matches!(
        other.prepare_bound_preliminary_use(&registry, &description, &signed.inputs()),
        Err(RegistryError::IntegrityMismatch)
    ));
    let original_description = signed.context.description_digest;
    signed.context.description_digest = ids.base_encoder;
    assert!(matches!(
        selected.prepare_with_preliminary_use(&registry, &description, &signed.inputs()),
        Err(RegistryError::IntegrityMismatch)
    ));
    signed.context.description_digest = original_description;
    let mut changed_description = description.clone();
    changed_description.push(b' ');
    assert!(matches!(
        selected.prepare_with_preliminary_use(&registry, &changed_description, &signed.inputs()),
        Err(RegistryError::IntegrityMismatch)
    ));
    let mut invalid_signature = signed.grant_signature;
    invalid_signature[0] ^= 1;
    let mut inputs = signed.inputs();
    inputs.grant_signature = &invalid_signature;
    assert!(matches!(
        selected.prepare_with_preliminary_use(&registry, &description, &inputs),
        Err(RegistryError::IntegrityMismatch)
    ));
    let other_key = ed25519_dalek::SigningKey::from_bytes(&[8; 32])
        .verifying_key()
        .to_bytes();
    let mut inputs = signed.inputs();
    inputs.issuer_public_key = &other_key;
    assert!(matches!(
        selected.prepare_with_preliminary_use(&registry, &description, &inputs),
        Err(RegistryError::IntegrityMismatch)
    ));
    let mut bad_status = signed.status_signature;
    bad_status[0] ^= 1;
    let mut inputs = signed.inputs();
    inputs.status_signature = &bad_status;
    assert!(matches!(
        selected.prepare_with_preliminary_use(&registry, &description, &inputs),
        Err(RegistryError::IntegrityMismatch)
    ));
    signed.context.now_utc_seconds = 180;
    assert!(
        selected
            .prepare_with_preliminary_use(&registry, &description, &signed.inputs())
            .is_err()
    );
    signed.context.now_utc_seconds = 150;
    signed.context.minimum_status_revision = 6;
    assert!(
        selected
            .prepare_with_preliminary_use(&registry, &description, &signed.inputs())
            .is_err()
    );
    signed.context.minimum_status_revision = 5;
    signed.context.installation_digest = ids.base_encoder;
    assert!(
        selected
            .prepare_with_preliminary_use(&registry, &description, &signed.inputs())
            .is_err()
    );
    let revoked = SyntheticUse::new(&bytes, &description, true);
    assert!(
        selected
            .prepare_with_preliminary_use(&registry, &description, &revoked.inputs())
            .is_err()
    );
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    assert_eq!(registry.view().unwrap().revision(), 0);

    let mut wrong_size = manifest.clone();
    wrong_size["files"][0]["size"] = json!(999);
    let wrong_bytes = serde_json::to_vec(&wrong_size).unwrap();
    let wrong_selection = ManifestSelection::from_manifest(
        &wrong_bytes,
        ModelDigest(Sha256::digest(&wrong_bytes).into()),
        &description,
        "und",
    )
    .unwrap();
    let signed_wrong = SyntheticUse::new(&wrong_bytes, &description, false);
    assert!(
        wrong_selection
            .prepare_with_preliminary_use(&registry, &description, &signed_wrong.inputs())
            .is_err()
    );
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    assert_eq!(registry.view().unwrap().revision(), 0);

    fs::write(
        cache
            .root
            .join(format!("{}.gguf", ids.provider_833.to_hex())),
        b"tampered",
    )
    .unwrap();
    let valid = SyntheticUse::new(&bytes, &description, false);
    assert!(
        selected
            .prepare_with_preliminary_use(&registry, &description, &valid.inputs())
            .is_err()
    );
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    assert!(registry.view().unwrap().bundle().is_none());
}

#[test]
fn preliminary_use_keeps_exact_manifest_bytes_and_does_not_authorize_language() {
    use super::manifest::ManifestSelection;
    use crate::schema::calibration::{Abstention, Decision};
    use hmac::{Hmac, Mac};
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let description = serde_json::to_vec(&selection_description(&ids)).unwrap();
    let mut manifest = manifest_fixture(&cache, &ids, &description);
    manifest.as_object_mut().unwrap().remove("hmac_sha256");
    let key = [7u8; 32];
    let mut mac = Hmac::<Sha256>::new_from_slice(&key).unwrap();
    mac.update(b"fdec-model-candidate/v1\0");
    mac.update(&serde_json::to_vec(&manifest).unwrap());
    manifest["hmac_sha256"] = json!(format!("{:x}", mac.finalize().into_bytes()));
    let bytes = serde_json::to_vec(&manifest).unwrap();
    let mut newline = bytes.clone();
    newline.push(b'\n');
    let selected =
        ManifestSelection::from_authenticated_manifest(&newline, &key, &description, "xx").unwrap();
    let registry = SelectedRegistry::with_budget(&cache.root, 65536, 65536 * 3).unwrap();
    let without_newline = SyntheticUse::new(&bytes, &description, false);
    assert!(matches!(
        selected.prepare_with_preliminary_use(&registry, &description, &without_newline.inputs()),
        Err(RegistryError::IntegrityMismatch)
    ));
    let signed = SyntheticUse::new(&newline, &description, false);
    let candidate = selected
        .prepare_with_preliminary_use(&registry, &description, &signed.inputs())
        .unwrap();
    assert_eq!(candidate.bundle.language(), "xx");
    let head = SecurityHead::from_safetensors(
        candidate.bundle.component(Component::SpamHead).bytes(),
        &ids.spam_head.to_hex(),
    )
    .unwrap();
    let calibration = SecurityCalibration::from_json(
        candidate
            .bundle
            .component(Component::SpamCalibration)
            .bytes(),
        &ids.spam_calibration.to_hex(),
        &head,
        Specialist::Spam,
        "xx",
    )
    .unwrap();
    let score = head.score(&[0.0; 1024]).unwrap();
    assert_eq!(
        calibration.decide("xx", Some(&score)),
        Decision::Abstained(Abstention::Unsupported)
    );
    assert_eq!(registry.view().unwrap().revision(), 0);
    assert!(registry.view().unwrap().bundle().is_none());
}

#[test]
fn authenticated_manifest_binds_selection_and_rejects_tampering() {
    use super::manifest::ManifestSelection;
    use hmac::{Hmac, Mac};
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let description = serde_json::to_vec(&selection_description(&ids)).unwrap();
    let mut manifest = manifest_fixture(&cache, &ids, &description);
    manifest.as_object_mut().unwrap().remove("hmac_sha256");
    let key = [7u8; 32];
    let mut mac = Hmac::<Sha256>::new_from_slice(&key).unwrap();
    mac.update(b"fdec-model-candidate/v1\0");
    mac.update(&serde_json::to_vec(&manifest).unwrap());
    manifest["hmac_sha256"] = json!(format!("{:x}", mac.finalize().into_bytes()));
    let bytes = serde_json::to_vec(&manifest).unwrap();
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &key, &description, "und").unwrap();
    assert!(selected.identities().provider_833 == ids.provider_833);
    let registry = SelectedRegistry::with_budget(&cache.root, 65536, 65536 * 3).unwrap();
    registry
        .activate(
            selected.prepare(&registry, &description).unwrap(),
            0,
            |_| true,
        )
        .unwrap();
    assert!(
        ManifestSelection::from_authenticated_manifest(&bytes, &[8; 32], &description, "und")
            .is_err()
    );
    let mut bad_description = description.clone();
    bad_description.push(b' ');
    assert!(
        ManifestSelection::from_authenticated_manifest(&bytes, &key, &bad_description, "und")
            .is_err()
    );
    manifest["files"][0]["size"] = json!(999);
    let tampered = serde_json::to_vec(&manifest).unwrap();
    assert!(
        ManifestSelection::from_authenticated_manifest(&tampered, &key, &description, "und")
            .is_err()
    );
    assert_eq!(registry.view().unwrap().revision(), 1);
    assert!(
        registry
            .view()
            .unwrap()
            .bundle()
            .unwrap()
            .component(Component::Provider833)
            .digest()
            == ids.provider_833
    );
}

#[test]
fn selected_manifest_binds_atomic_bundle_and_rejects_bad_records() {
    use super::manifest::ManifestSelection;
    let mut cache = Cache::new();
    let ids = cache.fixture(1);
    let description = serde_json::to_vec(&selection_description(&ids)).unwrap();
    let mut manifest = manifest_fixture(&cache, &ids, &description);
    let bytes = serde_json::to_vec(&manifest).unwrap();
    let digest = ModelDigest(Sha256::digest(&bytes).into());
    let selected = ManifestSelection::from_manifest(&bytes, digest, &description, "und").unwrap();
    assert!(selected.identities().provider_833 == ids.provider_833);
    let registry = SelectedRegistry::with_budget(&cache.root, 65536, 65536 * 3).unwrap();
    assert_eq!(
        registry.activate(
            selected.prepare(&registry, &description).unwrap(),
            0,
            |_| true
        ),
        Ok(1)
    );
    assert!(matches!(
        ManifestSelection::from_manifest(&bytes, ids.base_encoder, &description, "und"),
        Err(RegistryError::IntegrityMismatch)
    ));
    let mut bad = description.clone();
    bad.push(b' ');
    assert!(ManifestSelection::from_manifest(&bytes, digest, &bad, "und").is_err());
    let duplicate = manifest["files"][0].clone();
    manifest["files"].as_array_mut().unwrap().push(duplicate);
    let data = serde_json::to_vec(&manifest).unwrap();
    assert!(matches!(
        ManifestSelection::from_manifest(
            &data,
            ModelDigest(Sha256::digest(&data).into()),
            &description,
            "und"
        ),
        Err(RegistryError::ValidationRejected)
    ));
    manifest = manifest_fixture(&cache, &ids, &description);
    manifest["files"][0]["path"] = json!("../classifier.gguf");
    let data = serde_json::to_vec(&manifest).unwrap();
    assert!(matches!(
        ManifestSelection::from_manifest(
            &data,
            ModelDigest(Sha256::digest(&data).into()),
            &description,
            "und"
        ),
        Err(RegistryError::ValidationRejected)
    ));
    manifest = manifest_fixture(&cache, &ids, &description);
    manifest["files"].as_array_mut().unwrap().remove(0);
    let data = serde_json::to_vec(&manifest).unwrap();
    assert!(matches!(
        ManifestSelection::from_manifest(
            &data,
            ModelDigest(Sha256::digest(&data).into()),
            &description,
            "und"
        ),
        Err(RegistryError::ValidationRejected)
    ));
    manifest = manifest_fixture(&cache, &ids, &description);
    manifest["files"][0]["size"] = json!(99);
    let data = serde_json::to_vec(&manifest).unwrap();
    let wrong_size = ManifestSelection::from_manifest(
        &data,
        ModelDigest(Sha256::digest(&data).into()),
        &description,
        "und",
    )
    .unwrap();
    assert!(matches!(
        wrong_size.prepare(&registry, &description),
        Err(RegistryError::ValidationRejected)
    ));
    assert_eq!(registry.view().unwrap().revision(), 1);
    assert_eq!(
        registry
            .view()
            .unwrap()
            .bundle()
            .unwrap()
            .component(Component::Provider833)
            .bytes(),
        b"a\x01"
    );
}

#[test]
#[ignore = "requires original manifest, selection and contract streamed from the authenticated archive"]
fn original_manifest_binds_selected_artifact_identities() {
    use super::manifest::ManifestSelection;
    let mut bytes = Vec::new();
    std::io::Read::read_to_end(&mut std::io::stdin().lock(), &mut bytes).unwrap();
    let length = usize::try_from(u64::from_le_bytes(bytes[..8].try_into().unwrap())).unwrap();
    let selection_length =
        usize::try_from(u64::from_le_bytes(bytes[8..16].try_into().unwrap())).unwrap();
    let manifest_end = 16 + length;
    let selection_end = manifest_end + selection_length;
    let expected =
        ModelDigest::parse("c5c9711c7c0e2fb8155ca8337cccf50c16de0e2300179540e1af407c8f024689")
            .unwrap();
    let selected = ManifestSelection::from_manifest(
        &bytes[16..manifest_end],
        expected,
        &bytes[manifest_end..selection_end],
        "und",
    )
    .unwrap();
    assert_eq!(
        selected.identities().provider_833.to_hex(),
        "7177e7cb16cfc4990b496e30ab8aaf2352372daf5b4f988c1b0c881d723f5734"
    );
    assert_eq!(
        selected.identities().provider_1234.to_hex(),
        "af411bd55069c6f3e7c70b92bb8dd1d897a270b666687cd0e828cfb27266f30f"
    );
    assert_eq!(
        selected.identities().base_encoder.to_hex(),
        "6d77a71f2c00533fe715b0bc3da14cbc648f98400fa830810d503193807f857e"
    );
    assert!(selected.identities().prompt_833 == selected.identities().prompt_1234);
    let contract = &bytes[selection_end..];
    let actual_contract = ModelDigest(Sha256::digest(contract).into());
    assert!(actual_contract == selected.identities().prompt_833);
    assert!(
        EvaluatedPrompt::from_json(
            contract,
            &selected.identities().prompt_833_canonical.to_hex()
        )
        .is_ok()
    );
}

#[test]
#[ignore = "requires the locally verified original selected classifier description"]
fn original_selection_description_matches_producer_format() {
    let mut bytes = Vec::new();
    std::io::Read::read_to_end(&mut std::io::stdin().lock(), &mut bytes).unwrap();
    let expected =
        ModelDigest::parse("5406ce2eac1606d55371e0429e8fc820062c2887deb7c0456d7c1de5448c1249")
            .unwrap();
    let value: serde_json::Value = serde_json::from_slice(&bytes).unwrap();
    let parse = |value: &serde_json::Value| ModelDigest::parse(value.as_str().unwrap()).unwrap();
    let mut cache = Cache::new();
    let mut ids = cache.fixture(1);
    ids.prompt_833_canonical =
        parse(&value["general_providers"]["833_step650"]["inference_contract_sha256"]);
    ids.prompt_1234_canonical =
        parse(&value["general_providers"]["1234_step960"]["inference_contract_sha256"]);
    ids.spam_head = parse(&value["security"]["spam"]["weights_sha256"]);
    ids.phishing_head = parse(&value["security"]["phishing"]["weights_sha256"]);
    ids.spam_calibration = parse(&value["security"]["spam"]["calibration_sha256"]);
    ids.phishing_calibration = parse(&value["security"]["phishing"]["calibration_sha256"]);
    assert_eq!(ids.verify_selection(&bytes, expected), Ok(()));
}
