use super::*;
use serde_json::json;
use std::fs;
use std::sync::Barrier;
use std::sync::atomic::{AtomicU64, Ordering};
use std::thread;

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
