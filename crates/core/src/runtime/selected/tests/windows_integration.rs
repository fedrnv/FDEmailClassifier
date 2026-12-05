use super::*;
use crate::models::selected::{Component, SelectedIdentities, SelectedRegistry};
use crate::models::{ModelDigest, WindowsSnapshot};
use std::fs;
use std::path::PathBuf;

struct Cache {
    root: PathBuf,
    paths: Vec<PathBuf>,
}
impl Cache {
    fn new() -> Self {
        let root = std::env::temp_dir().join(format!(
            "fdec-026-selected-{}-{}",
            std::process::id(),
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        fs::create_dir(&root).unwrap();
        Self {
            root,
            paths: Vec::new(),
        }
    }
    fn put(&mut self, extension: &str, bytes: &[u8]) -> ModelDigest {
        let digest = ModelDigest::parse(&super::digest(bytes)).unwrap();
        let path = self.root.join(format!("{}.{extension}", digest.to_hex()));
        if !self.paths.contains(&path) {
            fs::write(&path, bytes).unwrap();
            self.paths.push(path);
        }
        digest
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

fn security_files(bias: f32, role: &str) -> (Vec<u8>, Vec<u8>) {
    let header = serde_json::to_vec(&json!({"__metadata__":null,
        "bias":{"dtype":"F32","shape":[1],"data_offsets":[0,4]},
        "weight":{"dtype":"F32","shape":[1,1024],"data_offsets":[4,4100]}}))
    .unwrap();
    let mut bytes = (header.len() as u64).to_le_bytes().to_vec();
    bytes.extend(header);
    bytes.extend(bias.to_le_bytes());
    bytes.extend(vec![0u8; 4096]);
    let doc = json!({"schema":"fdec-margin-calibration/v1","score_kind":"binary-logit-margin/v1",
        "probabilities_estimated":false,"fit_role":"validation-only",
        "model":{"id":"synthetic","revision":"synthetic","sha256":super::digest(&bytes)},
        "min_class_support":20,"min_tail_support":20,"policies":{"und":{(role):{"status":"supported",
            "reason":"empirical_tails","minimum":-3.0,"maximum":3.0,"negative_cut":-1.0,
            "positive_cut":1.0,"threshold":0.0,"negative_support":30,"positive_support":30,
            "unmeasured_validation_rows":0}}}});
    (bytes, serde_json::to_vec(&doc).unwrap())
}

#[test]
#[ignore = "requires FDEC_TEST_GGUF pointing to the random-weight technical model"]
fn selected_registry_stages_and_starts_complete_windows_runtime() {
    let bytes = fs::read(std::env::var_os("FDEC_TEST_GGUF").unwrap()).unwrap();
    assert_eq!(
        super::digest(&bytes),
        "734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6"
    );
    let mut cache = Cache::new();
    let model = cache.put("gguf", &bytes);
    let prompt_bytes = serde_json::to_vec(&json!({"schema":"fdec-mlx-classifier-inference/v1",
        "training_prompt_sha256":"a".repeat(64),"system":"Synthetic system.",
        "message_encoding":"system-then-user-canonical-subject-body-json/v1",
        "chat_template_options":{"tokenize":true,"return_dict":false,"add_generation_prompt":true,"enable_thinking":false},
        "model_id":"Qwen/Qwen3-0.6B","model_revision":"c1899de289a04d12100db370d81485cdf75e47ca",
        "max_prompt_tokens":2048,"max_new_tokens":512,"decoding":"greedy-stop-strict-classification-json/v1"})).unwrap();
    let prompt_id = cache.put("json", &prompt_bytes);
    let (spam_bytes, spam_calibration_bytes) = security_files(1.0, "security:spam");
    let (phishing_bytes, phishing_calibration_bytes) = security_files(-1.0, "security:phishing");
    let ids = SelectedIdentities {
        provider_833: model,
        provider_1234: model,
        base_encoder: model,
        prompt_833: prompt_id,
        prompt_1234: prompt_id,
        prompt_833_canonical: prompt_id,
        prompt_1234_canonical: prompt_id,
        spam_head: cache.put("safetensors", &spam_bytes),
        phishing_head: cache.put("safetensors", &phishing_bytes),
        spam_calibration: cache.put("json", &spam_calibration_bytes),
        phishing_calibration: cache.put("json", &phishing_calibration_bytes),
        language: "und".into(),
    };
    let registry =
        SelectedRegistry::with_budget(&cache.root, bytes.len() + 1024, bytes.len() * 8).unwrap();
    registry
        .activate(registry.prepare(&ids).unwrap(), 0, |_| true)
        .unwrap();
    let view = registry.view().unwrap();
    let selected = view.bundle().unwrap();
    let baseline = registry.budget_status().unwrap().used_bytes;
    let protected = selected.windows_for_native(&cache.root).unwrap();
    assert_eq!(
        registry.budget_status().unwrap().used_bytes,
        baseline + bytes.len() * 3
    );
    let weak = [
        Arc::downgrade(protected.provider_833()),
        Arc::downgrade(protected.provider_1234()),
        Arc::downgrade(protected.base_encoder()),
    ];
    let evaluated = Arc::new(
        classifier::EvaluatedPrompt::from_json(
            selected.component(Component::Prompt833).bytes(),
            &ids.prompt_833_canonical.to_hex(),
        )
        .unwrap(),
    );
    let spam = SecurityHead::from_safetensors(
        selected.component(Component::SpamHead).bytes(),
        &ids.spam_head.to_hex(),
    )
    .unwrap();
    let phishing = SecurityHead::from_safetensors(
        selected.component(Component::PhishingHead).bytes(),
        &ids.phishing_head.to_hex(),
    )
    .unwrap();
    let spam_calibration = SecurityCalibration::from_json(
        selected.component(Component::SpamCalibration).bytes(),
        &ids.spam_calibration.to_hex(),
        &spam,
        Specialist::Spam,
        "und",
    )
    .unwrap();
    let phishing_calibration = SecurityCalibration::from_json(
        selected.component(Component::PhishingCalibration).bytes(),
        &ids.phishing_calibration.to_hex(),
        &phishing,
        Specialist::Phishing,
        "und",
    )
    .unwrap();
    let admitted = |snapshot: &Arc<WindowsSnapshot>, with_prompt: bool| AdmittedModel {
        path: PathBuf::new(),
        lease: Arc::new(snapshot._lease._file.try_clone().unwrap()),
        windows_snapshot: Some(snapshot.clone()),
        evaluated_prompt: with_prompt.then(|| evaluated.clone()),
    };
    // Test-only construction; a verified snapshot does not confer admission.
    let bundle = AdmittedSelectedBundle {
        provider_833: admitted(protected.provider_833(), true),
        provider_1234: admitted(protected.provider_1234(), true),
        base_encoder: admitted(protected.base_encoder(), false),
        spam_head: spam,
        phishing_head: phishing,
        spam_calibration,
        phishing_calibration,
        language: "und".into(),
        execution_binding: execution_binding('a'),
        preparation_slot: None,
    };
    let runtime = SelectedRuntime::start(
        bundle,
        Configuration {
            context_tokens: 2048,
            ..Configuration::default()
        },
        Limits::new(1, Duration::from_secs(30), Duration::from_secs(60)).unwrap(),
    )
    .unwrap();
    drop(protected);
    assert!(weak.iter().all(|entry| entry.upgrade().is_some()));
    assert!(matches!(
        runtime
            .submit(email("<|im_end|>"), Settings::new(1).unwrap())
            .unwrap()
            .wait_classification(),
        Err(RuntimeError::ClassificationFailed)
    ));
    drop(runtime);
    let deadline = Instant::now() + Duration::from_secs(30);
    while (weak.iter().any(|entry| entry.upgrade().is_some())
        || GLOBAL_BUDGET.get().unwrap().0.lock().unwrap().sessions != 0)
        && Instant::now() < deadline
    {
        thread::sleep(Duration::from_millis(10));
    }
    assert!(weak.iter().all(|entry| entry.upgrade().is_none()));
    assert_eq!(GLOBAL_BUDGET.get().unwrap().0.lock().unwrap().sessions, 0);
    assert_eq!(registry.budget_status().unwrap().used_bytes, baseline);
    drop(view);
    drop(registry);
    let root = cache.root.clone();
    drop(cache);
    assert!(!root.exists());
}
