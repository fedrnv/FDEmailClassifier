use super::*;
use crate::classifier::security::{SecurityCalibration, SecurityHead, Specialist};
use crate::email::{BodyFormat, Limits as EmailLimits, from_fields};
use crate::inference::{FinishReason, Generation};
use crate::schema::{Assessment, Priority, Status, SuggestedAction, Topic};
use serde_json::json;
use sha2::{Digest, Sha256};
use std::sync::atomic::AtomicUsize;

#[cfg(all(windows, feature = "llama-cpp"))]
mod windows_integration;

#[cfg(all(feature = "llama-cpp", any(target_os = "linux", windows)))]
mod observed_native;

fn digest(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn execution_binding(seed: char) -> SelectedExecutionBinding {
    let value = ModelDigest::parse(&seed.to_string().repeat(64)).unwrap();
    SelectedExecutionBinding {
        manifest: value,
        description: value,
        installation: value,
        issuer: [seed as u8; 32],
        grant: value,
        grant_id: value,
        evidence: value,
        language: "und".into(),
        components: [value; 9],
        profile: SelectedModelProfile::FULL,
    }
}
fn prompt() -> Arc<classifier::EvaluatedPrompt> {
    let value = json!({"schema":"fdec-mlx-classifier-inference/v1", "training_prompt_sha256":"a".repeat(64),
        "system":"Synthetic system.", "message_encoding":"system-then-user-canonical-subject-body-json/v1",
        "chat_template_options":{"tokenize":true,"return_dict":false,"add_generation_prompt":true,"enable_thinking":false},
        "model_id":"Qwen/Qwen3-0.6B", "model_revision":"c1899de289a04d12100db370d81485cdf75e47ca",
        "max_prompt_tokens":2048,"max_new_tokens":512,"decoding":"greedy-stop-strict-classification-json/v1"});
    let bytes = serde_json::to_vec(&value).unwrap();
    Arc::new(classifier::EvaluatedPrompt::from_json(&bytes, &digest(&bytes)).unwrap())
}
fn head(weight: f32, target: Specialist) -> (SecurityHead, SecurityCalibration) {
    let header = serde_json::to_vec(&json!({"__metadata__":null,
        "bias":{"dtype":"F32","shape":[1],"data_offsets":[0,4]},
        "weight":{"dtype":"F32","shape":[1,1024],"data_offsets":[4,4100]}}))
    .unwrap();
    let mut bytes = (header.len() as u64).to_le_bytes().to_vec();
    bytes.extend(header);
    bytes.extend(0.0_f32.to_le_bytes());
    bytes.extend(weight.to_le_bytes());
    bytes.extend(vec![0u8; 4092]);
    let head_digest = digest(&bytes);
    let head = SecurityHead::from_safetensors(&bytes, &head_digest).unwrap();
    let key = match target {
        Specialist::Spam => "security:spam",
        Specialist::Phishing => "security:phishing",
    };
    let doc = json!({"schema":"fdec-margin-calibration/v1","score_kind":"binary-logit-margin/v1",
        "probabilities_estimated":false,"fit_role":"validation-only",
        "model":{"id":"synthetic","revision":"synthetic","sha256":head_digest},
        "min_class_support":20,"min_tail_support":20,"policies":{"und":{(key):{"status":"supported",
            "reason":"empirical_tails","minimum":-3.0,"maximum":3.0,"negative_cut":-1.0,
            "positive_cut":1.0,"threshold":0.0,"negative_support":30,"positive_support":30,
            "unmeasured_validation_rows":0}}}});
    let calibration = serde_json::to_vec(&doc).unwrap();
    let band =
        SecurityCalibration::from_json(&calibration, &digest(&calibration), &head, target, "und")
            .unwrap();
    (head, band)
}

struct Fake {
    role: u8,
    seen: Arc<Mutex<Vec<(u8, String)>>>,
    gate: Arc<AtomicBool>,
    entered: Arc<AtomicUsize>,
    invalid: bool,
}
impl Model for Fake {
    fn validate_untrusted_span(
        &mut self,
        input: &str,
        span: std::ops::Range<usize>,
        _: crate::inference::GuardPurpose,
        control: Option<&Control>,
    ) -> Result<(), InferenceError> {
        crate::inference::synthetic_span_guard(input, span, control)
    }
    fn effective_device(&self) -> Device {
        Device::Cpu
    }
    fn tokenize(&mut self, _: &str) -> Result<Vec<i32>, InferenceError> {
        Ok(vec![1])
    }
    fn generate(&mut self, _: &str, _: u32) -> Result<Vec<u8>, InferenceError> {
        unreachable!()
    }
    fn generate_controlled(
        &mut self,
        input: &str,
        _: u32,
        control: &Control,
    ) -> Result<Generation, InferenceError> {
        self.entered.fetch_add(1, Ordering::SeqCst);
        while !self.gate.load(Ordering::Acquire) {
            if control.should_stop() {
                return Err(InferenceError::Cancelled);
            }
            thread::sleep(Duration::from_millis(2));
        }
        self.seen
            .lock()
            .unwrap()
            .push((self.role, input.to_string()));
        let value = if self.invalid {
            "{}".to_owned()
        } else {
            let topic = if self.role == 1 {
                if input.contains("First") {
                    "finance"
                } else {
                    "shopping"
                }
            } else {
                "work"
            };
            let priority = if self.role == 1 && input.contains("First") {
                "low"
            } else if self.role == 2 && input.contains("Second") {
                "urgent"
            } else {
                "high"
            };
            let action = if self.role == 1 { "archive" } else { "reply" };
            format!(
                "{{\"schema_version\":\"1\",\"status\":\"classified\",\"topics\":[\"{topic}\"],\"priority\":\"{priority}\",\"security\":{{\"spam\":\"clear\",\"phishing\":\"unknown\",\"malware\":\"unknown\"}},\"suggested_action\":\"{action}\"}}"
            )
        };
        Ok(Generation {
            bytes: value.into_bytes(),
            finish_reason: FinishReason::EndOfSequence,
        })
    }
    fn security_features(&mut self, input: &str, _: &Control) -> Result<Vec<f32>, InferenceError> {
        self.seen
            .lock()
            .unwrap()
            .push((self.role, input.to_string()));
        let mut features = vec![0.0; 1024];
        features[0] = if input.contains("First") { 2.0 } else { -2.0 };
        Ok(features)
    }
}

fn components(
    seen: Arc<Mutex<Vec<(u8, String)>>>,
    gate: Arc<AtomicBool>,
    entered: Arc<AtomicUsize>,
    invalid: bool,
) -> Components {
    let make = |role| {
        Box::new(Fake {
            role,
            seen: seen.clone(),
            gate: gate.clone(),
            entered: entered.clone(),
            invalid,
        }) as Box<dyn Model>
    };
    let (spam_head, spam_calibration) = head(1.0, Specialist::Spam);
    let (phishing_head, phishing_calibration) = head(-1.0, Specialist::Phishing);
    Components {
        provider_833: Some(make(1)),
        provider_1234: Some(make(2)),
        base_encoder: Some(make(3)),
        prompt_833: prompt(),
        prompt_1234: prompt(),
        #[cfg(any(target_os = "linux", windows))]
        _preparation_slot: None,
        security: SecuritySource::Owned {
            spam_head,
            phishing_head,
            spam_calibration,
            phishing_calibration,
            language: "und".into(),
        },
    }
}
fn email(subject: &str) -> PreparedEmail {
    from_fields(
        subject,
        "Synthetic body",
        BodyFormat::Plain,
        EmailLimits::default(),
    )
    .unwrap()
}
fn limits() -> Limits {
    Limits::new(1, Duration::from_secs(3), Duration::from_secs(3)).unwrap()
}

fn bound_runtime(
    seed: char,
    gate: Arc<AtomicBool>,
    invalid: bool,
    limits: Limits,
) -> SelectedRuntime {
    let seen = Arc::new(Mutex::new(Vec::new()));
    let entered = Arc::new(AtomicUsize::new(0));
    SelectedRuntime::start_inner_bound(
        move || Ok(components(seen, gate, entered, invalid)),
        Configuration::default(),
        limits,
        Arc::new(Budget::default()),
        Some(Arc::new(execution_binding(seed))),
    )
    .unwrap()
}

#[cfg(all(
    target_os = "linux",
    target_pointer_width = "64",
    feature = "llama-cpp-shared-lora"
))]
pub(crate) fn test_plain_runtime_for_recheck() -> SelectedRuntime {
    bound_runtime('a', Arc::new(AtomicBool::new(true)), false, limits())
}

#[cfg(all(
    target_os = "linux",
    target_pointer_width = "64",
    feature = "llama-cpp-shared-lora"
))]
#[test]
fn quantized_request_rejects_ordinary_worker_even_if_mislabelled() {
    let mut runtime = bound_runtime('a', Arc::new(AtomicBool::new(true)), false, limits());
    assert!(matches!(
        runtime.submit_quantized_bound(email("fixture"), Settings::new(1).unwrap(), true),
        Err(RuntimeError::Unavailable)
    ));
    // Simulate an internal flag error; an ordinary worker must never produce
    // a quantized identity even when a distinct response channel reaches it.
    runtime.shared_origin_pid = Some(std::process::id());
    let request = runtime
        .submit_quantized_bound(email("fixture"), Settings::new(1).unwrap(), true)
        .unwrap();
    assert!(matches!(
        request.wait(),
        Err(SharedRequestError::Runtime(RuntimeError::Unavailable))
    ));
}

#[test]
fn bound_result_requires_one_receipt_and_the_exact_prepared_input() {
    let runtime = bound_runtime('a', Arc::new(AtomicBool::new(true)), false, limits());
    let mut request = runtime
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    let receipt = request.take_receipt().unwrap();
    assert!(request.take_receipt().is_none());
    let result = request.wait_bound_classification().unwrap();
    let matched = receipt.bind(result, &email("First")).unwrap();
    assert_eq!(matched.classification().status, Status::Classified);
    assert!(
        matched
            .result
            .execution_binding
            .matches(&execution_binding('a'))
    );
    assert!(
        !matched
            .result
            .execution_binding
            .matches(&execution_binding('b'))
    );

    let mut wrong = runtime
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    let receipt = wrong.take_receipt().unwrap();
    let result = wrong.wait_bound_classification().unwrap();
    assert!(matches!(
        receipt.bind(result, &email("Second")),
        Err(RuntimeError::InputRejected)
    ));

    let mut wrong = runtime
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    let receipt = wrong.take_receipt().unwrap();
    let result = wrong.wait_bound_classification().unwrap();
    let changed_body = from_fields(
        "First",
        "Different body",
        BodyFormat::Plain,
        EmailLimits::default(),
    )
    .unwrap();
    assert!(matches!(
        receipt.bind(result, &changed_body),
        Err(RuntimeError::InputRejected)
    ));

    let pair_a = from_fields("ab", "c", BodyFormat::Plain, EmailLimits::default()).unwrap();
    let pair_b = from_fields("a", "bc", BodyFormat::Plain, EmailLimits::default()).unwrap();
    assert_ne!(input_digest(&pair_a), input_digest(&pair_b));

    let mut wrong = runtime
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    let receipt = wrong.take_receipt().unwrap();
    let result = wrong.wait_bound_classification().unwrap();
    let truncated = from_fields(
        "First",
        "Synthetic body",
        BodyFormat::Plain,
        EmailLimits {
            subject_chars: 2,
            ..EmailLimits::default()
        },
    )
    .unwrap();
    assert!(truncated.subject_truncated());
    assert!(matches!(
        receipt.bind(result, &truncated),
        Err(RuntimeError::InputRejected)
    ));
}

#[test]
fn identical_inputs_and_distinct_sessions_cannot_exchange_receipts() {
    let first = bound_runtime('a', Arc::new(AtomicBool::new(true)), false, limits());
    let second = bound_runtime('a', Arc::new(AtomicBool::new(true)), false, limits());
    let mut request_a = first
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    let mut request_b = second
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    let receipt_a = request_a.take_receipt().unwrap();
    let receipt_b = request_b.take_receipt().unwrap();
    let result_a = request_a.wait_bound_classification().unwrap();
    let result_b = request_b.wait_bound_classification().unwrap();
    assert!(matches!(
        receipt_a.bind(result_b, &email("First")),
        Err(RuntimeError::InputRejected)
    ));
    assert!(matches!(
        receipt_b.bind(result_a, &email("First")),
        Err(RuntimeError::InputRejected)
    ));

    let same = bound_runtime(
        'a',
        Arc::new(AtomicBool::new(true)),
        false,
        Limits::new(2, Duration::from_secs(3), Duration::from_secs(3)).unwrap(),
    );
    let mut a = same
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    let mut b = same
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    let receipt_a = a.take_receipt().unwrap();
    let receipt_b = b.take_receipt().unwrap();
    let result_a = a.wait_bound_classification().unwrap();
    let result_b = b.wait_bound_classification().unwrap();
    assert!(matches!(
        receipt_a.bind(result_b, &email("First")),
        Err(RuntimeError::InputRejected)
    ));
    assert!(matches!(
        receipt_b.bind(result_a, &email("First")),
        Err(RuntimeError::InputRejected)
    ));
}

#[test]
fn bound_path_rejects_unbound_cancelled_and_failed_sessions() {
    let runtime = SelectedRuntime::start_inner(
        || {
            Ok(components(
                Arc::new(Mutex::new(Vec::new())),
                Arc::new(AtomicBool::new(true)),
                Arc::new(AtomicUsize::new(0)),
                false,
            ))
        },
        Configuration::default(),
        Limits::new(2, Duration::from_secs(3), Duration::from_secs(3)).unwrap(),
        Arc::new(Budget::default()),
    )
    .unwrap();
    let mut request = runtime
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    assert!(request.take_receipt().is_none());
    assert!(matches!(
        request.wait_bound_classification(),
        Err(RuntimeError::Unavailable)
    ));
    let ordinary = runtime
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    assert!(ordinary.wait_classification().is_ok());

    let blocked = bound_runtime('a', Arc::new(AtomicBool::new(false)), false, limits());
    let mut cancelled = blocked
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    let _receipt = cancelled.take_receipt().unwrap();
    cancelled.cancel();
    assert!(matches!(
        cancelled.wait_bound_classification(),
        Err(RuntimeError::Cancelled)
    ));

    let invalid = bound_runtime('a', Arc::new(AtomicBool::new(true)), true, limits());
    let mut request = invalid
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    let _receipt = request.take_receipt().unwrap();
    assert!(matches!(
        request.wait_bound_classification(),
        Err(RuntimeError::ClassificationFailed)
    ));

    let timed = bound_runtime(
        'a',
        Arc::new(AtomicBool::new(false)),
        false,
        Limits::new(1, Duration::from_millis(20), Duration::from_secs(3)).unwrap(),
    );
    let mut request = timed
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    let _receipt = request.take_receipt().unwrap();
    assert!(matches!(
        request.wait_bound_classification(),
        Err(RuntimeError::Timeout)
    ));
}

#[test]
fn execution_binding_checks_every_identity_field() {
    let original = execution_binding('a');
    let different = ModelDigest::parse(&"b".repeat(64)).unwrap();
    let mut changed = execution_binding('a');
    assert!(original.matches(&changed));
    changed.manifest = different;
    assert!(!original.matches(&changed));
    changed.manifest = original.manifest;
    changed.description = different;
    assert!(!original.matches(&changed));
    changed.description = original.description;
    changed.installation = different;
    assert!(!original.matches(&changed));
    changed.installation = original.installation;
    changed.issuer[0] ^= 1;
    assert!(!original.matches(&changed));
    changed.issuer = original.issuer;
    changed.grant = different;
    assert!(!original.matches(&changed));
    changed.grant = original.grant;
    changed.grant_id = different;
    assert!(!original.matches(&changed));
    changed.grant_id = original.grant_id;
    changed.evidence = different;
    assert!(!original.matches(&changed));
    changed.evidence = original.evidence;
    changed.language = "de".into();
    assert!(!original.matches(&changed));
    changed.language = original.language.clone();
    for index in 0..changed.components.len() {
        changed.components[index] = different;
        assert!(!original.matches(&changed));
        changed.components[index] = original.components[index];
    }
    assert!(original.matches(&changed));
}

#[test]
fn admitted_bundle_language_mismatch_fails_before_backend_start() {
    let executable = std::env::current_exe().unwrap();
    let dummy = || AdmittedModel {
        path: std::path::PathBuf::new(),
        lease: Arc::new(std::fs::File::open(&executable).unwrap()),
        #[cfg(windows)]
        windows_snapshot: None,
        evaluated_prompt: Some(prompt()),
    };
    let (spam_head, spam_calibration) = head(1.0, Specialist::Spam);
    let (phishing_head, phishing_calibration) = head(-1.0, Specialist::Phishing);
    let mut binding = execution_binding('a');
    binding.language = "de".into();
    let bundle = AdmittedSelectedBundle {
        provider_833: dummy(),
        provider_1234: dummy(),
        base_encoder: dummy(),
        spam_head,
        phishing_head,
        spam_calibration,
        phishing_calibration,
        language: "und".into(),
        execution_binding: binding,
        #[cfg(any(target_os = "linux", windows))]
        preparation_slot: None,
    };
    assert!(matches!(
        SelectedRuntime::start(bundle, Configuration::default(), limits()),
        Err(RuntimeError::Unavailable)
    ));
}

#[test]
fn startup_timeout_stops_later_component_loads_and_releases_reservations() {
    struct TrackedModel(Arc<AtomicUsize>);
    impl Model for TrackedModel {
        fn effective_device(&self) -> Device {
            Device::Cpu
        }
        fn tokenize(&mut self, _: &str) -> Result<Vec<i32>, InferenceError> {
            Ok(vec![1])
        }
        fn generate(&mut self, _: &str, _: u32) -> Result<Vec<u8>, InferenceError> {
            unreachable!()
        }
    }
    impl Drop for TrackedModel {
        fn drop(&mut self) {
            self.0.fetch_add(1, Ordering::SeqCst);
        }
    }
    for paused_role in [1, 2] {
        let executable = std::env::current_exe().unwrap();
        let dummy = || AdmittedModel {
            path: std::path::PathBuf::new(),
            lease: Arc::new(std::fs::File::open(&executable).unwrap()),
            #[cfg(windows)]
            windows_snapshot: None,
            evaluated_prompt: Some(prompt()),
        };
        let (spam_head, spam_calibration) = head(1.0, Specialist::Spam);
        let (phishing_head, phishing_calibration) = head(-1.0, Specialist::Phishing);
        let bundle = AdmittedSelectedBundle {
            provider_833: dummy(),
            provider_1234: dummy(),
            base_encoder: dummy(),
            spam_head,
            phishing_head,
            spam_calibration,
            phishing_calibration,
            language: "und".into(),
            execution_binding: execution_binding('a'),
            #[cfg(any(target_os = "linux", windows))]
            preparation_slot: None,
        };
        let count = Arc::new(AtomicUsize::new(0));
        let dropped = Arc::new(AtomicUsize::new(0));
        let worker_count = Arc::clone(&count);
        let worker_dropped = Arc::clone(&dropped);
        let budget = Arc::new(Budget::default());
        let observed_budget = Arc::clone(&budget);
        let (entered_tx, entered_rx) = mpsc::sync_channel(1);
        let (release_tx, release_rx) = mpsc::channel();
        let starter = thread::spawn(move || {
            SelectedRuntime::start_inner_bound_controlled(
                move |shutdown| {
                    SelectedRuntime::load_components_with(
                        bundle,
                        Configuration::default(),
                        shutdown,
                        |_, _| {
                            let role = worker_count.fetch_add(1, Ordering::SeqCst) + 1;
                            let loaded = Box::new(TrackedModel(Arc::clone(&worker_dropped)))
                                as Box<dyn Model>;
                            if role == paused_role {
                                entered_tx.send(()).unwrap();
                                release_rx.recv_timeout(Duration::from_secs(10)).unwrap();
                            }
                            Ok(loaded)
                        },
                    )
                },
                Configuration::default(),
                Limits::new(1, Duration::from_secs(1), Duration::from_secs(2)).unwrap(),
                budget,
                None,
            )
        });
        entered_rx.recv_timeout(Duration::from_secs(3)).unwrap();
        assert!(matches!(
            starter.join().unwrap(),
            Err(RuntimeError::Timeout)
        ));
        assert_eq!(observed_budget.0.lock().unwrap().sessions, 3);
        assert_eq!(count.load(Ordering::SeqCst), paused_role);
        assert_eq!(dropped.load(Ordering::SeqCst), 0);
        release_tx.send(()).unwrap();
        let deadline = Instant::now() + Duration::from_secs(5);
        while observed_budget.0.lock().unwrap().sessions != 0 && Instant::now() < deadline {
            thread::sleep(Duration::from_millis(2));
        }
        assert_eq!(observed_budget.0.lock().unwrap().sessions, 0);
        assert_eq!(count.load(Ordering::SeqCst), paused_role);
        assert_eq!(dropped.load(Ordering::SeqCst), paused_role);
    }
}

#[test]
#[ignore = "requires FDEC_TEST_BOUND_FIXTURE with the public synthetic signed candidate"]
fn bound_result_matches_actual_signed_candidate_and_later_status() {
    use crate::models::selected::{
        SelectedRegistry,
        manifest::ManifestSelection,
        use_authority::{SignedUseInputs, UseContext},
    };
    use std::{fs, path::PathBuf};

    let root = PathBuf::from(std::env::var_os("FDEC_TEST_BOUND_FIXTURE").unwrap());
    let read = |name: &str| fs::read(root.join(name)).unwrap();
    let manifest = read("manifest.bin");
    let description = read("description.bin");
    let issuer: [u8; 32] = read("issuer.bin").try_into().unwrap();
    let grant_a = read("grant-a.bin");
    let grant_b = read("grant-b.bin");
    let sig_a: [u8; 64] = read("grant-a.sig").try_into().unwrap();
    let sig_b: [u8; 64] = read("grant-b.sig").try_into().unwrap();
    let status5 = read("status-5.bin");
    let status6 = read("status-6-current.bin");
    let status_sig5: [u8; 64] = read("status-5.sig").try_into().unwrap();
    let status_sig6: [u8; 64] = read("status-6-current.sig").try_into().unwrap();
    let hash = |bytes: &[u8]| ModelDigest::parse(&digest(bytes)).unwrap();
    let context = |status: &[u8], revision, now| UseContext {
        manifest_digest: hash(&manifest),
        description_digest: hash(&description),
        installation_digest: ModelDigest::parse(&"d".repeat(64)).unwrap(),
        status_digest: hash(status),
        minimum_status_revision: revision,
        now_utc_seconds: now,
        maximum_status_age_seconds: 60,
        maximum_grant_lifetime_seconds: 100,
    };
    let context5 = context(&status5, 5, 150);
    let signed_a = SignedUseInputs {
        issuer_public_key: &issuer,
        grant_bytes: &grant_a,
        grant_signature: &sig_a,
        status_bytes: &status5,
        status_signature: &status_sig5,
        context: &context5,
    };
    let signed_b = SignedUseInputs {
        issuer_public_key: &issuer,
        grant_bytes: &grant_b,
        grant_signature: &sig_b,
        status_bytes: &status5,
        status_signature: &status_sig5,
        context: &context5,
    };
    let selection =
        ManifestSelection::from_manifest(&manifest, hash(&manifest), &description, "und").unwrap();
    let registry = SelectedRegistry::with_budget(&root, 65536, 65536 * 6).unwrap();
    let candidate = selection
        .prepare_language_bound_preliminary_use(&registry, &description, &signed_a)
        .unwrap();
    let other = selection
        .prepare_language_bound_preliminary_use(&registry, &description, &signed_b)
        .unwrap();
    let observation = candidate.observe_verified_use(&signed_a).unwrap();
    let binding = SelectedExecutionBinding::from_observation(&observation);
    assert!(binding.manifest == context5.manifest_digest);
    assert!(binding.description == context5.description_digest);
    assert!(binding.installation == context5.installation_digest);
    assert_eq!(binding.issuer, issuer);
    assert!(binding.grant == hash(&grant_a));
    assert!(binding.grant_id == observation.grant_id());
    assert!(binding.evidence == observation.evidence_digest());
    assert_eq!(binding.language, "und");
    for (index, role) in [
        Component::Provider833,
        Component::Provider1234,
        Component::BaseEncoder,
        Component::Prompt833,
        Component::Prompt1234,
        Component::SpamHead,
        Component::PhishingHead,
        Component::SpamCalibration,
        Component::PhishingCalibration,
    ]
    .into_iter()
    .enumerate()
    {
        assert!(binding.components[index] == candidate.component_digest(role));
    }
    let runtime = SelectedRuntime::start_inner_bound(
        || {
            Ok(components(
                Arc::new(Mutex::new(Vec::new())),
                Arc::new(AtomicBool::new(true)),
                Arc::new(AtomicUsize::new(0)),
                false,
            ))
        },
        Configuration::default(),
        limits(),
        Arc::new(Budget::default()),
        Some(Arc::new(binding)),
    )
    .unwrap();
    let mut request = runtime
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    let receipt = request.take_receipt().unwrap();
    let result = receipt
        .bind(
            request.wait_bound_classification().unwrap(),
            &email("First"),
        )
        .unwrap();
    assert!(result.matches_observation(&observation));
    let partial = SelectedModelProfile::new(true, false, false).unwrap();
    assert!(!result.matches_observation_with_profile(&observation, partial));
    let mut partial_binding = SelectedExecutionBinding::from_observation(&observation);
    partial_binding.profile = partial;
    let partial_runtime = SelectedRuntime::start_inner_bound_controlled_with_profile(
        |_| {
            let mut selected = components(
                Arc::new(Mutex::new(Vec::new())),
                Arc::new(AtomicBool::new(true)),
                Arc::new(AtomicUsize::new(0)),
                false,
            );
            selected.provider_1234 = None;
            selected.base_encoder = None;
            Ok(selected)
        },
        Configuration::default(),
        limits(),
        Arc::new(Budget::default()),
        Some(Arc::new(partial_binding)),
        partial,
    )
    .unwrap();
    let mut partial_request = partial_runtime
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    let partial_receipt = partial_request.take_receipt().unwrap();
    let partial_result = partial_receipt
        .bind(
            partial_request.wait_bound_classification().unwrap(),
            &email("First"),
        )
        .unwrap();
    assert!(!partial_result.matches_observation(&observation));
    assert!(partial_result.matches_observation_with_profile(&observation, partial));
    assert!(!partial_result.matches_observation_with_profile(
        &observation,
        SelectedModelProfile::new(false, true, false).unwrap()
    ));
    drop(partial_runtime);
    assert!(!result.matches_observation(&other.observe_verified_use(&signed_b).unwrap()));
    let context6 = context(&status6, 6, 150);
    let later = SignedUseInputs {
        issuer_public_key: &issuer,
        grant_bytes: &grant_a,
        grant_signature: &sig_a,
        status_bytes: &status6,
        status_signature: &status_sig6,
        context: &context6,
    };
    assert!(result.matches_observation(&candidate.observe_verified_use(&later).unwrap()));
    assert!(candidate.observe_verified_use(&signed_b).is_err());

    for variant in ["manifest", "description", "language", "issuer"] {
        let part = |name| read(&format!("variant-{variant}-{name}"));
        let different_manifest = part("manifest.bin");
        let different_description = part("description.bin");
        let different_issuer: [u8; 32] = part("issuer.bin").try_into().unwrap();
        let different_grant = part("grant.bin");
        let different_grant_sig: [u8; 64] = part("grant.sig").try_into().unwrap();
        let different_status = part("status.bin");
        let different_status_sig: [u8; 64] = part("status.sig").try_into().unwrap();
        let different_context = UseContext {
            manifest_digest: hash(&different_manifest),
            description_digest: hash(&different_description),
            installation_digest: context5.installation_digest,
            status_digest: hash(&different_status),
            minimum_status_revision: 5,
            now_utc_seconds: 150,
            maximum_status_age_seconds: 60,
            maximum_grant_lifetime_seconds: 100,
        };
        let different_inputs = SignedUseInputs {
            issuer_public_key: &different_issuer,
            grant_bytes: &different_grant,
            grant_signature: &different_grant_sig,
            status_bytes: &different_status,
            status_signature: &different_status_sig,
            context: &different_context,
        };
        let language = if variant == "language" { "de" } else { "und" };
        let selected = ManifestSelection::from_manifest(
            &different_manifest,
            hash(&different_manifest),
            &different_description,
            language,
        )
        .unwrap();
        let different = selected
            .prepare_language_bound_preliminary_use(
                &registry,
                &different_description,
                &different_inputs,
            )
            .unwrap();
        let other_observation = different.observe_verified_use(&different_inputs).unwrap();
        assert!(
            !result.matches_observation(&other_observation),
            "variant {variant}"
        );
    }
}

#[cfg(all(windows, feature = "llama-cpp"))]
#[test]
#[ignore = "requires FDEC_TEST_GGUF pointing to the random-weight technical model"]
fn windows_selected_native_startup_retains_and_releases_protected_leases() {
    use crate::models::{ModelDigest, Registry, WindowsSnapshot};
    use std::fs;

    struct OwnedCache {
        root: std::path::PathBuf,
        model: std::path::PathBuf,
    }
    impl Drop for OwnedCache {
        fn drop(&mut self) {
            let _ = fs::remove_file(&self.model);
            let _ = fs::remove_dir(&self.root);
        }
    }
    let original = std::path::PathBuf::from(std::env::var_os("FDEC_TEST_GGUF").unwrap());
    let bytes = fs::read(&original).unwrap();
    let sha = digest(&bytes);
    assert_eq!(
        sha,
        "734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6"
    );
    let root = std::env::temp_dir().join(format!(
        "fdec-026-native-{}-{}",
        std::process::id(),
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap()
            .as_nanos()
    ));
    fs::create_dir(&root).unwrap();
    let cache = OwnedCache {
        model: root.join(format!("{sha}.gguf")),
        root,
    };
    fs::write(&cache.model, &bytes).unwrap();
    let registry = Registry::with_budget(&cache.root, bytes.len() + 1024, bytes.len() * 5).unwrap();
    registry
        .activate(
            registry.prepare(ModelDigest::parse(&sha).unwrap()).unwrap(),
            0,
            |_| true,
        )
        .unwrap();
    let view = registry.view().unwrap();
    let snapshot = view.snapshot().unwrap();
    let baseline = registry.budget_status().unwrap().used_bytes;
    let stage = || Arc::new(snapshot.windows_for_native(&cache.root).unwrap());
    let admitted = |snapshot: &Arc<WindowsSnapshot>, with_prompt: bool| AdmittedModel {
        path: std::path::PathBuf::new(),
        lease: Arc::new(snapshot._lease._file.try_clone().unwrap()),
        windows_snapshot: Some(snapshot.clone()),
        evaluated_prompt: with_prompt.then(prompt),
    };
    let bundle = |a: &Arc<WindowsSnapshot>, b: &Arc<WindowsSnapshot>, c: &Arc<WindowsSnapshot>| {
        let (spam_head, spam_calibration) = head(1.0, Specialist::Spam);
        let (phishing_head, phishing_calibration) = head(-1.0, Specialist::Phishing);
        AdmittedSelectedBundle {
            provider_833: admitted(a, true),
            provider_1234: admitted(b, true),
            base_encoder: admitted(c, false),
            spam_head,
            phishing_head,
            spam_calibration,
            phishing_calibration,
            language: "und".into(),
            execution_binding: execution_binding('a'),
            preparation_slot: None,
        }
    };
    let config = Configuration::default();
    let limits = Limits::new(1, Duration::from_secs(30), Duration::from_secs(60)).unwrap();
    let wait_released = |weak: &[std::sync::Weak<WindowsSnapshot>]| {
        let deadline = Instant::now() + Duration::from_secs(30);
        let permits = || GLOBAL_BUDGET.get().unwrap().0.lock().unwrap().sessions;
        while (weak.iter().any(|entry| entry.upgrade().is_some()) || permits() != 0)
            && Instant::now() < deadline
        {
            thread::sleep(Duration::from_millis(10));
        }
        assert!(weak.iter().all(|entry| entry.upgrade().is_none()));
        assert_eq!(permits(), 0);
        assert_eq!(registry.budget_status().unwrap().used_bytes, baseline);
    };

    let protected = [stage(), stage(), stage()];
    let weak: Vec<_> = protected.iter().map(Arc::downgrade).collect();
    let runtime = SelectedRuntime::start(
        bundle(&protected[0], &protected[1], &protected[2]),
        config,
        limits,
    )
    .unwrap();
    drop(protected);
    assert!(weak.iter().all(|entry| entry.upgrade().is_some()));
    assert_eq!(
        registry.budget_status().unwrap().used_bytes,
        baseline + bytes.len() * 3
    );
    drop(runtime);
    wait_released(&weak);

    // Sharing a protected handle across simultaneous native loads fails after
    // two successful loads, so the first two models must be cleaned up too.
    let first = stage();
    let second = stage();
    let weak = [Arc::downgrade(&first), Arc::downgrade(&second)];
    assert!(matches!(
        SelectedRuntime::start(bundle(&first, &second, &first), config, limits),
        Err(RuntimeError::Unavailable)
    ));
    drop(first);
    drop(second);
    wait_released(&weak);
    let root = cache.root.clone();
    drop(cache);
    assert!(!root.exists());
}

#[test]
fn selected_route_keeps_each_request_and_security_results_together() {
    let seen = Arc::new(Mutex::new(Vec::new()));
    let gate = Arc::new(AtomicBool::new(false));
    let entered = Arc::new(AtomicUsize::new(0));
    let (s, g, e) = (seen.clone(), gate.clone(), entered.clone());
    let runtime = SelectedRuntime::start_inner(
        move || Ok(components(s, g, e, false)),
        Configuration::default(),
        limits(),
        Arc::new(Budget::default()),
    )
    .unwrap();
    let first = runtime
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    let timeout = Instant::now() + Duration::from_secs(2);
    while entered.load(Ordering::SeqCst) == 0 && Instant::now() < timeout {
        thread::sleep(Duration::from_millis(2));
    }
    assert!(entered.load(Ordering::SeqCst) > 0);
    let second = runtime
        .submit(email("Second"), Settings::new(1).unwrap())
        .unwrap();
    gate.store(true, Ordering::Release);
    for (subject, request) in [("First", first), ("Second", second)] {
        let outcome = request.wait_classification().unwrap();
        assert_eq!(outcome.status, Status::Classified);
        assert_eq!(outcome.suggested_action, SuggestedAction::Reply);
        assert_eq!(outcome.security.malware, Assessment::Unknown);
        if subject == "First" {
            assert_eq!(outcome.topics, [Topic::Finance]);
            assert_eq!(outcome.priority, Priority::High);
            assert_eq!(outcome.security.spam, Assessment::Flagged);
            assert_eq!(outcome.security.phishing, Assessment::Clear);
        } else {
            assert_eq!(outcome.topics, [Topic::Shopping]);
            assert_eq!(outcome.priority, Priority::Urgent);
            assert_eq!(outcome.security.spam, Assessment::Clear);
            assert_eq!(outcome.security.phishing, Assessment::Flagged);
        }
        let json = serde_json::to_vec(&outcome).unwrap();
        assert_eq!(
            serde_json::from_slice::<Classification>(&json).unwrap(),
            outcome
        );
    }
    let calls = seen.lock().unwrap();
    assert_eq!(calls.len(), 6);
    for (index, subject) in ["First", "Second"].iter().enumerate() {
        for (role, text) in &calls[index * 3..index * 3 + 3] {
            assert!(text.contains(subject));
            assert!((1..=3).contains(role));
        }
    }
}

#[test]
fn selected_route_cancels_and_rejects_queue_overflow_and_incomplete_output() {
    let seen = Arc::new(Mutex::new(Vec::new()));
    let gate = Arc::new(AtomicBool::new(false));
    let entered = Arc::new(AtomicUsize::new(0));
    let (s, g, e) = (seen.clone(), gate.clone(), entered.clone());
    let runtime = SelectedRuntime::start_inner(
        move || Ok(components(s, g, e, false)),
        Configuration::default(),
        limits(),
        Arc::new(Budget::default()),
    )
    .unwrap();
    let first = runtime
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    let timeout = Instant::now() + Duration::from_secs(2);
    while entered.load(Ordering::SeqCst) == 0 && Instant::now() < timeout {
        thread::sleep(Duration::from_millis(2));
    }
    assert!(entered.load(Ordering::SeqCst) > 0);
    let second = runtime
        .submit(email("Second"), Settings::new(1).unwrap())
        .unwrap();
    assert!(matches!(
        runtime.submit(email("Third"), Settings::new(1).unwrap()),
        Err(RuntimeError::Busy)
    ));
    first.cancel();
    assert!(matches!(
        first.wait_classification(),
        Err(RuntimeError::Cancelled)
    ));
    gate.store(true, Ordering::Release);
    assert!(second.wait_classification().is_ok());
    let (s, g, e) = (seen.clone(), gate.clone(), entered.clone());
    let invalid = SelectedRuntime::start_inner(
        move || Ok(components(s, g, e, true)),
        Configuration::default(),
        limits(),
        Arc::new(Budget::default()),
    )
    .unwrap();
    assert!(matches!(
        invalid
            .submit(email("Invalid"), Settings::new(1).unwrap())
            .unwrap()
            .wait_classification(),
        Err(RuntimeError::ClassificationFailed)
    ));
}

#[test]
fn selected_route_uses_first_valid_output_and_recovers_from_backend_error() {
    use crate::schema::calibration::unassessed_result;

    #[derive(Clone, Copy, Debug, PartialEq, Eq)]
    enum Failure {
        Unavailable,
        TooLong,
        Malformed,
        Unknown,
        Abstained,
    }

    struct FailsFirst {
        inner: Fake,
        failure: Failure,
    }

    impl Model for FailsFirst {
        fn validate_untrusted_span(
            &mut self,
            input: &str,
            span: std::ops::Range<usize>,
            purpose: crate::inference::GuardPurpose,
            control: Option<&Control>,
        ) -> Result<(), InferenceError> {
            self.inner
                .validate_untrusted_span(input, span, purpose, control)
        }
        fn effective_device(&self) -> Device {
            self.inner.effective_device()
        }

        fn tokenize(&mut self, text: &str) -> Result<Vec<i32>, InferenceError> {
            if text.contains("First") {
                match self.failure {
                    Failure::Unavailable => return Err(InferenceError::BackendUnavailable),
                    Failure::TooLong => return Err(InferenceError::ContextLimit),
                    _ => {}
                }
            }
            self.inner.tokenize(text)
        }

        fn generate(&mut self, text: &str, max_tokens: u32) -> Result<Vec<u8>, InferenceError> {
            self.inner.generate(text, max_tokens)
        }

        fn generate_controlled(
            &mut self,
            input: &str,
            max_tokens: u32,
            control: &Control,
        ) -> Result<Generation, InferenceError> {
            if input.contains("First") {
                let bytes = match self.failure {
                    Failure::Malformed => b"{}".to_vec(),
                    Failure::Unknown | Failure::Abstained => {
                        let mut result = unassessed_result();
                        if self.failure == Failure::Unknown {
                            result.status = Status::Unknown;
                        }
                        assert!(result.validate().is_ok());
                        serde_json::to_vec(&result).unwrap()
                    }
                    Failure::Unavailable | Failure::TooLong => unreachable!(),
                };
                return Ok(Generation {
                    bytes,
                    finish_reason: FinishReason::EndOfSequence,
                });
            }
            self.inner.generate_controlled(input, max_tokens, control)
        }
    }

    for role in [1, 2] {
        for failure in [
            Failure::Unavailable,
            Failure::TooLong,
            Failure::Malformed,
            Failure::Unknown,
            Failure::Abstained,
        ] {
            let seen = Arc::new(Mutex::new(Vec::new()));
            let gate = Arc::new(AtomicBool::new(true));
            let entered = Arc::new(AtomicUsize::new(0));
            let (s, g, e) = (seen.clone(), gate.clone(), entered.clone());
            let runtime = SelectedRuntime::start_inner(
                move || {
                    let mut parts = components(s.clone(), g.clone(), e.clone(), false);
                    let failing = Box::new(FailsFirst {
                        inner: Fake {
                            role,
                            seen: s,
                            gate: g,
                            entered: e,
                            invalid: false,
                        },
                        failure,
                    });
                    if role == 1 {
                        parts.provider_833 = Some(failing);
                    } else {
                        parts.provider_1234 = Some(failing);
                    }
                    Ok(parts)
                },
                Configuration::default(),
                limits(),
                Arc::new(Budget::default()),
            )
            .unwrap();

            let result = runtime
                .submit(email("First"), Settings::new(1).unwrap())
                .unwrap()
                .wait_classification();
            if matches!(failure, Failure::Unavailable | Failure::TooLong) {
                assert!(matches!(result, Err(RuntimeError::ClassificationFailed)));
                assert!(seen.lock().unwrap().iter().all(|(role, _)| *role != 3));
            } else {
                let fallback = result.unwrap();
                assert_eq!(fallback.status, Status::Classified);
                assert_eq!(
                    fallback.topics,
                    if role == 1 {
                        vec![Topic::Work]
                    } else {
                        vec![Topic::Finance]
                    },
                    "role {role}, failure {failure:?} must use the surviving provider"
                );
                assert_eq!(
                    fallback.priority,
                    if role == 1 {
                        Priority::High
                    } else {
                        Priority::Low
                    }
                );
                assert_eq!(
                    fallback.suggested_action,
                    if role == 1 {
                        SuggestedAction::Reply
                    } else {
                        SuggestedAction::Archive
                    }
                );
                assert_eq!(fallback.security.spam, Assessment::Flagged);
                assert_eq!(fallback.security.phishing, Assessment::Clear);
                assert_eq!(fallback.security.malware, Assessment::Unknown);
                assert!(seen.lock().unwrap().iter().any(|(role, _)| *role == 3));
            }

            let recovered = runtime
                .submit(email("Second"), Settings::new(1).unwrap())
                .unwrap()
                .wait_classification()
                .unwrap();
            assert_eq!(recovered.status, Status::Classified);
            assert_eq!(recovered.topics, [Topic::Shopping]);
            assert_eq!(recovered.priority, Priority::Urgent);
        }
    }
}

#[test]
fn cancellation_handle_stops_an_active_wait_without_stopping_the_next_request() {
    fn assert_send_sync<T: Send + Sync>() {}
    assert_send_sync::<SelectedCancellationHandle>();

    let seen = Arc::new(Mutex::new(Vec::new()));
    let gate = Arc::new(AtomicBool::new(false));
    let entered = Arc::new(AtomicUsize::new(0));
    let (s, g, e) = (seen.clone(), gate.clone(), entered.clone());
    let runtime = SelectedRuntime::start_inner(
        move || Ok(components(s, g, e, false)),
        Configuration::default(),
        limits(),
        Arc::new(Budget::default()),
    )
    .unwrap();
    let first = runtime
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    let deadline = Instant::now() + Duration::from_secs(2);
    while entered.load(Ordering::SeqCst) == 0 && Instant::now() < deadline {
        thread::sleep(Duration::from_millis(2));
    }
    assert!(entered.load(Ordering::SeqCst) > 0);
    let second = runtime
        .submit(email("Second"), Settings::new(1).unwrap())
        .unwrap();
    let cancellation = first.cancellation_handle();
    let clone = cancellation.clone();
    let (started_tx, started_rx) = mpsc::channel();
    let (result_tx, result_rx) = mpsc::channel();
    let waiter = thread::spawn(move || {
        started_tx.send(()).unwrap();
        result_tx.send(first.wait_classification()).unwrap();
    });
    started_rx.recv().unwrap();
    assert!(matches!(
        result_rx.recv_timeout(Duration::from_millis(30)),
        Err(mpsc::RecvTimeoutError::Timeout)
    ));
    clone.cancel();
    assert!(matches!(
        result_rx.recv_timeout(Duration::from_secs(2)).unwrap(),
        Err(RuntimeError::Cancelled),
    ));
    waiter.join().unwrap();
    // A stale or repeatedly used handle still addresses only the first request.
    cancellation.cancel();
    gate.store(true, Ordering::Release);
    let result = second.wait_classification().unwrap();
    assert_eq!(result.topics, [Topic::Shopping]);
    assert_eq!(result.priority, Priority::Urgent);
}

#[test]
fn cancellation_handle_stops_a_queued_wait_without_stopping_the_active_request() {
    let seen = Arc::new(Mutex::new(Vec::new()));
    let gate = Arc::new(AtomicBool::new(false));
    let entered = Arc::new(AtomicUsize::new(0));
    let (s, g, e) = (seen.clone(), gate.clone(), entered.clone());
    let runtime = SelectedRuntime::start_inner(
        move || Ok(components(s, g, e, false)),
        Configuration::default(),
        limits(),
        Arc::new(Budget::default()),
    )
    .unwrap();
    let first = runtime
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    let deadline = Instant::now() + Duration::from_secs(2);
    while entered.load(Ordering::SeqCst) == 0 && Instant::now() < deadline {
        thread::sleep(Duration::from_millis(2));
    }
    assert!(entered.load(Ordering::SeqCst) > 0);
    let second = runtime
        .submit(email("Second"), Settings::new(1).unwrap())
        .unwrap();
    let cancellation = second.cancellation_handle();
    let (started_tx, started_rx) = mpsc::channel();
    let (result_tx, result_rx) = mpsc::channel();
    let waiter = thread::spawn(move || {
        started_tx.send(()).unwrap();
        result_tx.send(second.wait_classification()).unwrap();
    });
    started_rx.recv().unwrap();
    assert!(matches!(
        result_rx.recv_timeout(Duration::from_millis(30)),
        Err(mpsc::RecvTimeoutError::Timeout)
    ));
    cancellation.cancel();
    assert!(matches!(
        result_rx.recv_timeout(Duration::from_secs(2)).unwrap(),
        Err(RuntimeError::Cancelled),
    ));
    waiter.join().unwrap();
    gate.store(true, Ordering::Release);
    let result = first.wait_classification().unwrap();
    assert_eq!(result.topics, [Topic::Finance]);
    assert_eq!(result.priority, Priority::High);
    assert!(
        seen.lock()
            .unwrap()
            .iter()
            .all(|(_, input)| !input.contains("Second"))
    );
}

#[test]
fn dropping_or_reusing_a_handle_does_not_cancel_other_requests() {
    let runtime = SelectedRuntime::start_inner(
        || {
            Ok(components(
                Arc::new(Mutex::new(Vec::new())),
                Arc::new(AtomicBool::new(true)),
                Arc::new(AtomicUsize::new(0)),
                false,
            ))
        },
        Configuration::default(),
        limits(),
        Arc::new(Budget::default()),
    )
    .unwrap();
    let first = runtime
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    let handle = first.cancellation_handle();
    drop(handle.clone());
    assert_eq!(
        first.wait_classification().unwrap().topics,
        [Topic::Finance]
    );
    let second = runtime
        .submit(email("Second"), Settings::new(1).unwrap())
        .unwrap();
    handle.cancel();
    assert_eq!(
        second.wait_classification().unwrap().topics,
        [Topic::Shopping]
    );
}

#[test]
fn classification_keeps_unsupported_security_unknown_and_expires() {
    let make = || {
        let mut c = components(
            Arc::new(Mutex::new(Vec::new())),
            Arc::new(AtomicBool::new(true)),
            Arc::new(AtomicUsize::new(0)),
            false,
        );
        if let SecuritySource::Owned { language, .. } = &mut c.security {
            *language = "de".into();
        }
        Ok(c)
    };
    let runtime = SelectedRuntime::start_inner(
        make,
        Configuration::default(),
        limits(),
        Arc::new(Budget::default()),
    )
    .unwrap();
    let result = runtime
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap()
        .wait_classification()
        .unwrap();
    assert_eq!(result.security.spam, Assessment::Unknown);
    assert_eq!(result.security.phishing, Assessment::Unknown);
    assert_eq!(result.security.malware, Assessment::Unknown);
    let intermediate = runtime
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap()
        .wait()
        .unwrap();
    assert_eq!(intermediate.general.topics(), &[Topic::Finance]);

    let blocked = || {
        Ok(components(
            Arc::new(Mutex::new(Vec::new())),
            Arc::new(AtomicBool::new(false)),
            Arc::new(AtomicUsize::new(0)),
            false,
        ))
    };
    let short = Limits::new(1, Duration::from_millis(50), Duration::from_secs(3)).unwrap();
    let runtime = SelectedRuntime::start_inner(
        blocked,
        Configuration::default(),
        short,
        Arc::new(Budget::default()),
    )
    .unwrap();
    let request = runtime
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    assert!(matches!(
        request.wait_classification(),
        Err(RuntimeError::Timeout)
    ));
}

#[test]
fn selected_reservations_fail_closed_and_rollback_partial_acquisition() {
    let budget = Arc::new(Budget::default());
    let config = Configuration {
        threads: 16,
        ..Configuration::default()
    };
    assert!(matches!(
        SelectedRuntime::start_inner(|| unreachable!(), config, limits(), budget.clone()),
        Err(RuntimeError::ResourceLimit)
    ));
    let used = budget.0.lock().unwrap();
    assert_eq!(used.sessions, 0);
    assert_eq!(used.threads, 0);
}

#[test]
fn unexpected_backend_device_is_rejected_at_startup() {
    struct UnexpectedGpu;
    impl Model for UnexpectedGpu {
        fn effective_device(&self) -> Device {
            Device::Gpu
        }
        fn tokenize(&mut self, _: &str) -> Result<Vec<i32>, InferenceError> {
            unreachable!()
        }
        fn generate(&mut self, _: &str, _: u32) -> Result<Vec<u8>, InferenceError> {
            unreachable!()
        }
    }
    let result = SelectedRuntime::start_inner(
        || {
            let mut c = components(
                Arc::new(Mutex::new(Vec::new())),
                Arc::new(AtomicBool::new(true)),
                Arc::new(AtomicUsize::new(0)),
                false,
            );
            c.base_encoder = Some(Box::new(UnexpectedGpu));
            Ok(c)
        },
        Configuration::default(),
        limits(),
        Arc::new(Budget::default()),
    );
    assert!(matches!(result, Err(RuntimeError::Unavailable)));
}

#[test]
fn seven_profiles_load_only_selected_roles_and_compose_safe_results() {
    assert!(matches!(
        SelectedModelProfile::new(false, false, false),
        Err(RuntimeError::InvalidLimits)
    ));
    assert_eq!(SelectedModelProfile::default(), SelectedModelProfile::FULL);
    for mask in 1u8..8 {
        let profile =
            SelectedModelProfile::new(mask & 1 != 0, mask & 2 != 0, mask & 4 != 0).unwrap();
        let executable = std::env::current_exe().unwrap();
        let admitted = |role: u8| AdmittedModel {
            path: std::path::PathBuf::from(format!("synthetic-{role}")),
            lease: Arc::new(std::fs::File::open(&executable).unwrap()),
            #[cfg(windows)]
            windows_snapshot: None,
            evaluated_prompt: Some(prompt()),
        };
        let (spam_head, spam_calibration) = head(1.0, Specialist::Spam);
        let (phishing_head, phishing_calibration) = head(-1.0, Specialist::Phishing);
        let mut binding = execution_binding('a');
        binding.profile = profile;
        let bundle = AdmittedSelectedBundle {
            provider_833: admitted(1),
            provider_1234: admitted(2),
            base_encoder: admitted(3),
            spam_head,
            phishing_head,
            spam_calibration,
            phishing_calibration,
            language: "und".into(),
            execution_binding: binding.clone(),
            #[cfg(any(target_os = "linux", windows))]
            preparation_slot: None,
        };
        let loaded = Arc::new(Mutex::new(Vec::new()));
        let loaded_worker = Arc::clone(&loaded);
        let seen = Arc::new(Mutex::new(Vec::new()));
        let seen_worker = Arc::clone(&seen);
        let budget = Arc::new(Budget::default());
        let runtime = SelectedRuntime::start_inner_bound_controlled_with_profile(
            move |shutdown| {
                SelectedRuntime::load_components_with_profile(
                    bundle,
                    Configuration::default(),
                    shutdown,
                    move |model, _| {
                        let name = model.path.to_string_lossy();
                        let role = match name.as_ref() {
                            "synthetic-1" => 1,
                            "synthetic-2" => 2,
                            "synthetic-3" => 3,
                            _ => return Err(InferenceError::ModelUnavailable),
                        };
                        loaded_worker.lock().unwrap().push(role);
                        Ok(Box::new(Fake {
                            role,
                            seen: Arc::clone(&seen_worker),
                            gate: Arc::new(AtomicBool::new(true)),
                            entered: Arc::new(AtomicUsize::new(0)),
                            invalid: false,
                        }) as Box<dyn Model>)
                    },
                    profile,
                )
            },
            Configuration::default(),
            limits(),
            Arc::clone(&budget),
            Some(Arc::new(binding)),
            profile,
        )
        .unwrap();
        let expected: Vec<u8> = (1..=3)
            .filter(|role| mask & (1 << (role - 1)) != 0)
            .collect();
        assert_eq!(*loaded.lock().unwrap(), expected);
        assert_eq!(budget.0.lock().unwrap().sessions, expected.len());
        let result = runtime
            .submit(email("First"), Settings::new(1).unwrap())
            .unwrap()
            .wait_classification()
            .unwrap();
        if mask & 3 == 0 {
            assert_eq!(result.status, Status::Abstained);
            assert!(result.topics.is_empty());
            assert_eq!(result.priority, Priority::Unknown);
            assert_eq!(result.suggested_action, SuggestedAction::Review);
        } else {
            assert_eq!(result.status, Status::Classified);
            assert_eq!(
                result.topics,
                if mask & 1 != 0 {
                    vec![Topic::Finance]
                } else {
                    vec![Topic::Work]
                }
            );
            assert_eq!(
                result.priority,
                if mask & 2 != 0 {
                    Priority::High
                } else {
                    Priority::Low
                }
            );
            assert_eq!(
                result.suggested_action,
                if mask & 2 != 0 {
                    SuggestedAction::Reply
                } else {
                    SuggestedAction::Archive
                }
            );
        }
        assert_eq!(
            result.security.spam,
            if mask & 4 != 0 {
                Assessment::Flagged
            } else {
                Assessment::Unknown
            }
        );
        assert_eq!(
            result.security.phishing,
            if mask & 4 != 0 {
                Assessment::Clear
            } else {
                Assessment::Unknown
            }
        );
        assert_eq!(result.security.malware, Assessment::Unknown);
        let executed: Vec<u8> = seen.lock().unwrap().iter().map(|(role, _)| *role).collect();
        assert_eq!(executed, expected);
        drop(runtime);
        let deadline = Instant::now() + Duration::from_secs(3);
        while budget.0.lock().unwrap().sessions != 0 {
            assert!(Instant::now() < deadline);
            thread::sleep(Duration::from_millis(2));
        }
    }
}

#[test]
fn profile_binding_and_loaded_roles_must_agree() {
    let profile = SelectedModelProfile::new(true, false, false).unwrap();
    let calls = Arc::new(AtomicUsize::new(0));
    let called = Arc::clone(&calls);
    let mismatched = SelectedRuntime::start_inner_bound_controlled_with_profile(
        move |_| {
            called.fetch_add(1, Ordering::SeqCst);
            Err(InferenceError::BackendUnavailable)
        },
        Configuration::default(),
        limits(),
        Arc::new(Budget::default()),
        Some(Arc::new(execution_binding('a'))),
        profile,
    );
    assert!(matches!(mismatched, Err(RuntimeError::Unavailable)));
    assert_eq!(calls.load(Ordering::SeqCst), 0);
    let unexpected = SelectedRuntime::start_inner_bound_controlled_with_profile(
        |_| {
            Ok(components(
                Arc::new(Mutex::new(Vec::new())),
                Arc::new(AtomicBool::new(true)),
                Arc::new(AtomicUsize::new(0)),
                false,
            ))
        },
        Configuration::default(),
        limits(),
        Arc::new(Budget::default()),
        None,
        profile,
    );
    assert!(matches!(unexpected, Err(RuntimeError::Unavailable)));
}

#[test]
fn partial_profile_failures_and_cancellation_remain_closed() {
    let profile = SelectedModelProfile::new(true, false, false).unwrap();
    let budget = Arc::new(Budget::default());
    let failed = SelectedRuntime::start_inner_bound_controlled_with_profile(
        |_| Err(InferenceError::BackendUnavailable),
        Configuration::default(),
        limits(),
        Arc::clone(&budget),
        None,
        profile,
    );
    assert!(matches!(failed, Err(RuntimeError::Unavailable)));
    let deadline = Instant::now() + Duration::from_secs(3);
    while budget.0.lock().unwrap().sessions != 0 {
        assert!(Instant::now() < deadline);
        thread::sleep(Duration::from_millis(2));
    }

    let make = |invalid, gate: Arc<AtomicBool>, entered: Arc<AtomicUsize>| {
        SelectedRuntime::start_inner_bound_controlled_with_profile(
            move |_| {
                let mut selected =
                    components(Arc::new(Mutex::new(Vec::new())), gate, entered, invalid);
                selected.provider_1234 = None;
                selected.base_encoder = None;
                Ok(selected)
            },
            Configuration::default(),
            limits(),
            Arc::new(Budget::default()),
            None,
            profile,
        )
        .unwrap()
    };
    let invalid = make(
        true,
        Arc::new(AtomicBool::new(true)),
        Arc::new(AtomicUsize::new(0)),
    );
    let result = invalid
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap()
        .wait_classification();
    assert!(matches!(result, Err(RuntimeError::ClassificationFailed)));
    drop(invalid);

    let entered = Arc::new(AtomicUsize::new(0));
    let blocked = make(
        false,
        Arc::new(AtomicBool::new(false)),
        Arc::clone(&entered),
    );
    let request = blocked
        .submit(email("First"), Settings::new(1).unwrap())
        .unwrap();
    let cancellation = request.cancellation_handle();
    let deadline = Instant::now() + Duration::from_secs(3);
    while entered.load(Ordering::Acquire) == 0 {
        assert!(Instant::now() < deadline);
        thread::sleep(Duration::from_millis(2));
    }
    cancellation.cancel();
    assert!(matches!(
        request.wait_classification(),
        Err(RuntimeError::Cancelled)
    ));
}
