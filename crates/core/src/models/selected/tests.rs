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
