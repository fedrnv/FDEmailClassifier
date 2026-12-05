//! Test-only bridge. Synthetic signatures do not admit a model.
use super::*;
use crate::models::RegistryError;
use crate::models::selected::{
    SelectedRegistry,
    manifest::{ManifestSelection, native_preparation},
    use_authority::{SignedUseInputs, UseContext},
};
use std::{fs, path::PathBuf};

const TECHNICAL_SHA: &str = "734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6";
const TECHNICAL_SIZE: u64 = 15_676_512;

fn test_signed<'a>(
    issuer_public_key: &'a [u8; 32],
    grant_bytes: &'a [u8],
    grant_signature: &'a [u8; 64],
    status_bytes: &'a [u8],
    status_signature: &'a [u8; 64],
    context: &'a UseContext,
) -> SignedUseInputs<'a> {
    SignedUseInputs {
        issuer_public_key,
        grant_bytes,
        grant_signature,
        status_bytes,
        status_signature,
        context,
    }
}

// A stand-in for the binding's process-wide quota, never an admission.
struct QuotaGuard {
    dropped: Arc<AtomicBool>,
    released_after_snapshots: Arc<AtomicBool>,
    snapshots_gone: Box<dyn Fn() -> bool + Send>,
}
impl Drop for QuotaGuard {
    fn drop(&mut self) {
        self.released_after_snapshots
            .store((self.snapshots_gone)(), Ordering::SeqCst);
        self.dropped.store(true, Ordering::SeqCst);
    }
}

// Block one model destructor so the test can inspect the preparation slot
// while the worker is still destroying earlier Components fields.
struct DelayedDropModel {
    model: Box<dyn Model>,
    entered: mpsc::SyncSender<()>,
    release: mpsc::Receiver<()>,
}
impl Model for DelayedDropModel {
    fn effective_device(&self) -> Device {
        self.model.effective_device()
    }
    fn tokenize(&mut self, text: &str) -> Result<Vec<i32>, InferenceError> {
        self.model.tokenize(text)
    }
    fn generate(&mut self, prompt: &str, max_tokens: u32) -> Result<Vec<u8>, InferenceError> {
        self.model.generate(prompt, max_tokens)
    }
}
impl Drop for DelayedDropModel {
    fn drop(&mut self) {
        let _ = self.entered.send(());
        let _ = self.release.recv_timeout(Duration::from_secs(10));
    }
}

// Test-only adapter observes the real classifier's rendered prompt while
// bounding native generation on the random model to two tokens.
struct ObservedProvider<'a> {
    native: &'a mut dyn Model,
    generated: Option<(String, Vec<u8>, FinishReason)>,
}
impl Model for ObservedProvider<'_> {
    fn effective_device(&self) -> Device {
        self.native.effective_device()
    }
    fn tokenize(&mut self, text: &str) -> Result<Vec<i32>, InferenceError> {
        self.native.tokenize(text)
    }
    fn validate_untrusted_span(
        &mut self,
        input: &str,
        span: std::ops::Range<usize>,
        purpose: inference::GuardPurpose,
        control: Option<&Control>,
    ) -> Result<(), InferenceError> {
        self.native
            .validate_untrusted_span(input, span, purpose, control)
    }
    fn generate(&mut self, prompt: &str, max_tokens: u32) -> Result<Vec<u8>, InferenceError> {
        self.native.generate(prompt, max_tokens)
    }
    fn generate_controlled(
        &mut self,
        prompt: &str,
        _max_tokens: u32,
        control: &Control,
    ) -> Result<Generation, InferenceError> {
        let output = self.native.generate_controlled(prompt, 2, control)?;
        self.generated = Some((
            prompt.to_owned(),
            output.bytes.clone(),
            output.finish_reason,
        ));
        Ok(output)
    }
}

#[cfg(target_os = "linux")]
fn test_model(
    snapshot: &Arc<crate::models::SealedSnapshot>,
    prompt: Option<Arc<classifier::EvaluatedPrompt>>,
) -> AdmittedModel {
    AdmittedModel {
        path: snapshot.path().to_owned(),
        lease: snapshot._lease.clone(),
        evaluated_prompt: prompt,
    }
}

#[cfg(windows)]
fn test_model(
    snapshot: &Arc<crate::models::WindowsSnapshot>,
    prompt: Option<Arc<classifier::EvaluatedPrompt>>,
) -> AdmittedModel {
    AdmittedModel {
        path: PathBuf::new(),
        lease: Arc::new(snapshot._lease._file.try_clone().unwrap()),
        windows_snapshot: Some(Arc::clone(snapshot)),
        evaluated_prompt: prompt,
    }
}

#[test]
#[ignore = "requires FDEC_TEST_OBSERVED_NATIVE_FIXTURE generated from the fixed random GGUF"]
fn signed_snapshot_components_start_selected_cpu_runtime() {
    let root = PathBuf::from(std::env::var_os("FDEC_TEST_OBSERVED_NATIVE_FIXTURE").unwrap());
    let technical = root.join(format!("{TECHNICAL_SHA}.gguf"));
    assert_eq!(fs::metadata(&technical).unwrap().len(), TECHNICAL_SIZE);
    let bytes = fs::read(&technical).unwrap();
    assert_eq!(digest(&bytes), TECHNICAL_SHA);
    drop(bytes);

    let read = |name: &str| fs::read(root.join(name)).unwrap();
    let manifest = read("manifest.bin");
    let description = read("description.bin");
    let issuer: [u8; 32] = read("issuer.bin").try_into().unwrap();
    let grant = read("grant-a.bin");
    let grant_signature: [u8; 64] = read("grant-a.sig").try_into().unwrap();
    let status = read("status-5.bin");
    let status_signature: [u8; 64] = read("status-5.sig").try_into().unwrap();
    let hash = |value: &[u8]| ModelDigest::parse(&digest(value)).unwrap();
    let context = UseContext {
        manifest_digest: hash(&manifest),
        description_digest: hash(&description),
        installation_digest: ModelDigest::parse(&"d".repeat(64)).unwrap(),
        status_digest: hash(&status),
        minimum_status_revision: 5,
        now_utc_seconds: 150,
        maximum_status_age_seconds: 60,
        maximum_grant_lifetime_seconds: 100,
    };
    let signed = SignedUseInputs {
        issuer_public_key: &issuer,
        grant_bytes: &grant,
        grant_signature: &grant_signature,
        status_bytes: &status,
        status_signature: &status_signature,
        context: &context,
    };
    let selection =
        ManifestSelection::from_manifest(&manifest, hash(&manifest), &description, "und").unwrap();
    let size = usize::try_from(TECHNICAL_SIZE).unwrap();
    let registry = Arc::new(SelectedRegistry::with_budget(&root, size + 1024, size * 8).unwrap());
    let candidate = Arc::new(
        selection
            .prepare_language_bound_preliminary_use(&registry, &description, &signed)
            .unwrap(),
    );
    // Isolate the intentional foreign-origin resource leak in a subprocess.
    // This simulates the PID mismatch; it is not a real fork qualification.
    const FOREIGN: &str = "FDEC_TEST_SIMULATED_FOREIGN_OWNER";
    if let Some(mode) = std::env::var_os(FOREIGN) {
        #[cfg(target_os = "linux")]
        let bundle =
            native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed).unwrap();
        #[cfg(windows)]
        let bundle =
            native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed, &root)
                .unwrap();
        let dropped = Arc::new(AtomicBool::new(false));
        let guard = Box::new(QuotaGuard {
            dropped: Arc::clone(&dropped),
            released_after_snapshots: Arc::new(AtomicBool::new(false)),
            snapshots_gone: Box::new(|| true),
        });
        if mode == "bundle" {
            let mut bundle = bundle;
            bundle.simulate_foreign_origin();
            assert!(matches!(
                SelectedRuntime::start_host_controlled(
                    bundle,
                    &signed,
                    guard,
                    Configuration::default(),
                    limits()
                ),
                Err(RuntimeError::Unavailable)
            ));
        } else {
            assert_eq!(mode, "transfer");
            let mut transfer = bundle.into_rechecked_transfer(&signed).unwrap();
            transfer.simulate_foreign_origin();
            let owner = RetainedWorkerOwner::new(transfer, guard);
            assert!(matches!(
                SelectedRuntime::start_rechecked(
                    owner,
                    Configuration::default(),
                    limits(),
                    Arc::new(Budget::default())
                ),
                Err(RuntimeError::Unavailable)
            ));
        }
        assert!(!dropped.load(Ordering::SeqCst));
        println!("FDEC_FOREIGN_OWNER_CHECK_EXECUTED_V1");
        return;
    }
    for mode in ["bundle", "transfer"] {
        let mut child = std::process::Command::new(std::env::current_exe().unwrap())
        .args(["--exact", "runtime::selected::tests::observed_native::signed_snapshot_components_start_selected_cpu_runtime",
               "--ignored", "--test-threads=1", "--nocapture"])
        .env(FOREIGN, mode)
        .stdout(std::process::Stdio::piped())
        .stderr(std::process::Stdio::null())
        .spawn().unwrap();
        let child_deadline = Instant::now() + Duration::from_secs(30);
        loop {
            if let Some(status) = child.try_wait().unwrap() {
                assert!(status.success(), "foreign-origin subprocess failed");
                let mut output = String::new();
                std::io::Read::read_to_string(&mut child.stdout.take().unwrap(), &mut output)
                    .unwrap();
                assert!(output.contains("FDEC_FOREIGN_OWNER_CHECK_EXECUTED_V1"));
                break;
            }
            if Instant::now() >= child_deadline {
                child.kill().unwrap();
                child.wait().unwrap();
                panic!("foreign-origin subprocess timed out");
            }
            thread::sleep(Duration::from_millis(10));
        }
    }
    let observation = candidate.observe_verified_use(&signed).unwrap();
    let baseline = registry.budget_status().unwrap().used_bytes;
    #[cfg(target_os = "linux")]
    let prepared = native_preparation::prepare(&observation).unwrap();
    #[cfg(windows)]
    let prepared = native_preparation::prepare(&observation, &root).unwrap();
    assert_eq!(
        registry.budget_status().unwrap().used_bytes,
        baseline + size * 3
    );
    for role in [
        Component::Provider833,
        Component::Provider1234,
        Component::BaseEncoder,
    ] {
        assert!(candidate.component_digest(role) == ModelDigest::parse(TECHNICAL_SHA).unwrap());
    }
    // Both provider roles and the encoder use this same deliberately random
    // technical model. Exercise protected handles, not mutable cache paths.
    // Linux reopens the sealed descriptor path and Windows duplicates a handle.
    // Identical weights cannot demonstrate role permutation or model quality.
    let config = Configuration {
        context_tokens: 2048,
        ..Configuration::default()
    };
    let body = r#"{"body":"example","subject":"synthetic"}"#;
    let prefix = "<|im_start|>system\nSynthetic system.<|im_end|>\n<|im_start|>user\n";
    let suffix = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n";
    let prompt = format!("{prefix}{body}{suffix}");
    let mut generated = Vec::new();
    for (snapshot, descriptor) in [
        (
            prepared.models.provider_833(),
            Arc::clone(&prepared.prompt_833),
        ),
        (
            prepared.models.provider_1234(),
            Arc::clone(&prepared.prompt_1234),
        ),
    ] {
        let admitted = test_model(snapshot, Some(Arc::clone(&descriptor)));
        let mut native = inference::load(&admitted, config).unwrap();
        let mut provider = ObservedProvider {
            native: &mut *native,
            generated: None,
        };
        let control = Control::new(Instant::now() + Duration::from_secs(60));
        let input = from_fields(
            "synthetic",
            "example",
            BodyFormat::Plain,
            EmailLimits::default(),
        )
        .unwrap();
        let _random_result = classifier::classify_evaluated_controlled(
            &mut provider,
            &input,
            Settings::new(1).unwrap(),
            &descriptor,
            &control,
        );
        let (rendered, output, finish) = provider.generated.expect("native generation reached");
        assert_eq!(rendered, prompt);
        generated.push((output, finish));
    }
    assert_eq!(generated[0], generated[1]);

    let admitted = test_model(prepared.models.base_encoder(), None);
    let mut encoder = inference::load(&admitted, config).unwrap();
    let control = Control::new(Instant::now() + Duration::from_secs(60));
    encoder
        .validate_untrusted_span(
            body,
            0..body.len(),
            inference::GuardPurpose::SelectedSecurity,
            Some(&control),
        )
        .unwrap();
    let features = encoder.security_features(body, &control).unwrap();
    // Independent PyTorch reference from inference::tests for the same random
    // GGUF and canonical input. Native GGUF stores its weights as f16.
    let expected = [
        -2.4512365,
        0.5637928,
        1.8391148,
        -0.50628,
        0.6794248,
        -0.1292564,
        -1.8488709,
        0.49550772,
        -1.4260479,
        -0.86511457,
        0.05530124,
        -1.8200809,
        -0.42959988,
        -0.5282702,
        -0.61674315,
        0.53209466,
        0.18709366,
        -0.62665355,
        1.1039028,
        1.7273422,
        -0.2728506,
        -1.2668285,
        -1.1288997,
        -0.6039376,
        0.1863518,
        0.8997227,
        0.77578354,
        -0.49253383,
        0.8968744,
        -0.3922663,
        0.012148439,
        0.26888642,
    ];
    assert_eq!(features.len(), expected.len());
    assert!(
        features
            .iter()
            .zip(expected)
            .all(|(a, b)| (a - b).abs() < 0.02)
    );
    let prepared_email = from_fields(
        "synthetic",
        "example",
        BodyFormat::Plain,
        EmailLimits::default(),
    )
    .unwrap();
    assert!(matches!(
        security::extract_features(&mut *encoder, &prepared_email, &control),
        Err(classifier::ClassifyError::BackendUnavailable)
    ));
    drop(encoder);
    drop(admitted);

    // The selected security heads require 1024 values; test their synthetic
    // calibration separately, never pretending the 32-value encoder fits.
    assert!(prepared.spam_head.score(&features).is_err());
    assert!(prepared.phishing_head.score(&features).is_err());
    let synthetic = vec![0.0; 1024];
    let spam = prepared.spam_head.score(&synthetic).unwrap();
    let phishing = prepared.phishing_head.score(&synthetic).unwrap();
    assert_eq!(
        prepared.spam_calibration.decide("und", Some(&spam)),
        Decision::Flagged
    );
    assert_eq!(
        prepared.phishing_calibration.decide("und", Some(&phishing)),
        Decision::Clear
    );
    assert_ne!(
        prepared.spam_calibration.decide("und", Some(&phishing)),
        Decision::Flagged
    );
    // Drop the direct probe, then exercise the actual opaque bundle and its
    // exclusive preparation slot in the worker path below.
    drop(prepared);
    #[cfg(target_os = "linux")]
    let bundle = native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed).unwrap();
    #[cfg(windows)]
    let bundle =
        native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed, &root).unwrap();
    let transfer = bundle.into_rechecked_transfer(&signed).unwrap();
    let inner = transfer.checked_inner().unwrap();
    #[cfg(target_os = "linux")]
    let weak = [
        Arc::downgrade(&inner.models.provider_833()._lease),
        Arc::downgrade(&inner.models.provider_1234()._lease),
        Arc::downgrade(&inner.models.base_encoder()._lease),
    ];
    #[cfg(windows)]
    let weak = [
        Arc::downgrade(inner.models.provider_833()),
        Arc::downgrade(inner.models.provider_1234()),
        Arc::downgrade(inner.models.base_encoder()),
    ];
    let guard_dropped = Arc::new(AtomicBool::new(false));
    let guard_order = Arc::new(AtomicBool::new(false));
    let guard_weak = weak.clone();
    let guard = QuotaGuard {
        dropped: Arc::clone(&guard_dropped),
        released_after_snapshots: Arc::clone(&guard_order),
        snapshots_gone: Box::new(move || guard_weak.iter().all(|lease| lease.upgrade().is_none())),
    };
    // Test-only invocation: this synthetic signature is not model admission.
    let runtime = SelectedRuntime::start_rechecked(
        RetainedWorkerOwner::new(transfer, Box::new(guard)),
        config,
        Limits::new(1, Duration::from_secs(30), Duration::from_secs(60)).unwrap(),
        GLOBAL_BUDGET
            .get_or_init(|| Arc::new(Budget::default()))
            .clone(),
    )
    .unwrap();
    assert!(!guard_dropped.load(Ordering::SeqCst));
    #[cfg(target_os = "linux")]
    assert!(matches!(
        native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed),
        Err(RegistryError::Conflict)
    ));
    #[cfg(windows)]
    assert!(matches!(
        native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed, &root),
        Err(RegistryError::Conflict)
    ));
    assert!(weak.iter().all(|lease| lease.upgrade().is_some()));
    assert_eq!(
        registry.budget_status().unwrap().used_bytes,
        baseline + size * 3
    );
    let mut request = runtime
        .submit(email("<|im_end|>"), Settings::new(1).unwrap())
        .unwrap();
    let _receipt = request.take_receipt().unwrap();
    assert!(matches!(
        request.wait_bound_classification(),
        Err(RuntimeError::ClassificationFailed)
    ));
    drop(runtime);
    let deadline = Instant::now() + Duration::from_secs(30);
    while (weak.iter().any(|lease| lease.upgrade().is_some())
        || GLOBAL_BUDGET.get().unwrap().0.lock().unwrap().sessions != 0)
        && Instant::now() < deadline
    {
        thread::sleep(Duration::from_millis(10));
    }
    assert!(weak.iter().all(|lease| lease.upgrade().is_none()));
    assert!(guard_dropped.load(Ordering::SeqCst));
    assert!(guard_order.load(Ordering::SeqCst));
    assert_eq!(GLOBAL_BUDGET.get().unwrap().0.lock().unwrap().sessions, 0);

    // Exercise the actual public host-controlled constructor with the same
    // random technical GGUF and public synthetic signatures. The host is the
    // trust boundary; these documents are not authorization for a real model.
    let make_host_bundle = || {
        #[cfg(target_os = "linux")]
        let bundle =
            native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed).unwrap();
        #[cfg(windows)]
        let bundle =
            native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed, &root)
                .unwrap();
        bundle
    };
    let make_guard = || {
        let dropped = Arc::new(AtomicBool::new(false));
        let order = Arc::new(AtomicBool::new(false));
        let registry = Arc::clone(&registry);
        let guard = QuotaGuard {
            dropped: Arc::clone(&dropped),
            released_after_snapshots: Arc::clone(&order),
            snapshots_gone: Box::new(move || {
                registry.budget_status().unwrap().used_bytes == baseline
            }),
        };
        (Box::new(guard) as Box<dyn Send>, dropped, order)
    };
    let (guard, dropped, order) = make_guard();
    let runtime = SelectedRuntime::start_host_controlled(
        make_host_bundle(),
        &signed,
        guard,
        config,
        Limits::new(1, Duration::from_secs(30), Duration::from_secs(60)).unwrap(),
    )
    .unwrap();
    assert!(!dropped.load(Ordering::SeqCst));
    #[cfg(target_os = "linux")]
    assert!(matches!(
        native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed),
        Err(RegistryError::Conflict)
    ));
    #[cfg(windows)]
    assert!(matches!(
        native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed, &root),
        Err(RegistryError::Conflict)
    ));
    let mut request = runtime
        .submit(email("<|im_end|>"), Settings::new(1).unwrap())
        .unwrap();
    assert!(request.take_receipt().is_some());
    assert!(matches!(
        request.wait_bound_classification(),
        Err(RuntimeError::ClassificationFailed)
    ));
    drop(runtime);
    let deadline = Instant::now() + Duration::from_secs(30);
    while (!dropped.load(Ordering::SeqCst)
        || GLOBAL_BUDGET.get().unwrap().0.lock().unwrap().sessions != 0)
        && Instant::now() < deadline
    {
        thread::sleep(Duration::from_millis(10));
    }
    assert!(dropped.load(Ordering::SeqCst));
    assert!(order.load(Ordering::SeqCst));

    // The public host constructor must start compact profiles with exactly
    // their model reservations while retaining the whole protected bundle.
    for (profile, count) in [
        (SelectedModelProfile::new(true, false, false).unwrap(), 1),
        (SelectedModelProfile::new(false, false, true).unwrap(), 1),
        (SelectedModelProfile::new(true, true, false).unwrap(), 2),
    ] {
        let (guard, dropped, order) = make_guard();
        let runtime = SelectedRuntime::start_host_controlled_with_profile(
            make_host_bundle(),
            &signed,
            guard,
            config,
            Limits::new(1, Duration::from_secs(30), Duration::from_secs(60)).unwrap(),
            profile,
        )
        .unwrap();
        assert_eq!(
            GLOBAL_BUDGET.get().unwrap().0.lock().unwrap().sessions,
            count
        );
        assert_eq!(
            registry.budget_status().unwrap().used_bytes,
            baseline + size * 3
        );
        drop(runtime);
        let deadline = Instant::now() + Duration::from_secs(30);
        while (!dropped.load(Ordering::SeqCst)
            || GLOBAL_BUDGET.get().unwrap().0.lock().unwrap().sessions != 0)
            && Instant::now() < deadline
        {
            thread::sleep(Duration::from_millis(10));
        }
        assert!(dropped.load(Ordering::SeqCst));
        assert!(order.load(Ordering::SeqCst));
    }

    let other_grant = read("grant-b.bin");
    let other_signature: [u8; 64] = read("grant-b.sig").try_into().unwrap();
    let invalid_signature = [0_u8; 64];
    let context_with = |status_digest, revision, now| UseContext {
        manifest_digest: context.manifest_digest,
        description_digest: context.description_digest,
        installation_digest: context.installation_digest,
        status_digest,
        minimum_status_revision: revision,
        now_utc_seconds: now,
        maximum_status_age_seconds: context.maximum_status_age_seconds,
        maximum_grant_lifetime_seconds: context.maximum_grant_lifetime_seconds,
    };
    let wrong_digest = context_with(hash(b"different status"), 5, 150);
    let wrong_floor = context_with(context.status_digest, 6, 150);
    let expired = context_with(context.status_digest, 5, 180);
    use ed25519_dalek::{Signer, SigningKey};
    let key = SigningKey::from_bytes(&[7; 32]);
    assert_eq!(key.verifying_key().to_bytes(), issuer);
    let other_key = SigningKey::from_bytes(&[8; 32]);
    let other_issuer = other_key.verifying_key().to_bytes();
    let mut other_grant_message = b"fdec-private-use-grant/v2\0".to_vec();
    other_grant_message.extend_from_slice(&grant);
    let other_grant_signature = other_key.sign(&other_grant_message).to_bytes();
    let mut other_status_message = b"fdec-private-use-status/v1\0".to_vec();
    other_status_message.extend_from_slice(&status);
    let other_status_signature = other_key.sign(&other_status_message).to_bytes();
    test_signed(
        &other_issuer,
        &grant,
        &other_grant_signature,
        &status,
        &other_status_signature,
        &context,
    )
    .verify_language("und")
    .unwrap();
    let mut v1_value: serde_json::Value = serde_json::from_slice(&grant).unwrap();
    v1_value.as_object_mut().unwrap().remove("languages");
    v1_value["schema"] = serde_json::json!("fdec-private-use-grant/v1");
    let v1_grant = serde_json::to_vec(&v1_value).unwrap();
    let mut grant_message = b"fdec-private-use-grant/v1\0".to_vec();
    grant_message.extend_from_slice(&v1_grant);
    let v1_signature = key.sign(&grant_message).to_bytes();
    let revoked_status = serde_json::to_vec(&serde_json::json!({"expires_at":180,
        "installation_sha256":"d".repeat(64), "issued_at":120, "revision":6,
        "revoked_grants":["a".repeat(64)], "schema":"fdec-private-use-status/v1"}))
    .unwrap();
    let mut status_message = b"fdec-private-use-status/v1\0".to_vec();
    status_message.extend_from_slice(&revoked_status);
    let revoked_signature = key.sign(&status_message).to_bytes();
    let revoked_context = context_with(hash(&revoked_status), 6, 150);
    let negatives = [
        test_signed(
            &issuer,
            &grant,
            &grant_signature,
            &status,
            &invalid_signature,
            &context,
        ),
        test_signed(
            &other_issuer,
            &grant,
            &other_grant_signature,
            &status,
            &other_status_signature,
            &context,
        ),
        test_signed(
            &issuer,
            &v1_grant,
            &v1_signature,
            &status,
            &status_signature,
            &context,
        ),
        test_signed(
            &issuer,
            &other_grant,
            &other_signature,
            &status,
            &status_signature,
            &context,
        ),
        test_signed(
            &issuer,
            &grant,
            &grant_signature,
            &status,
            &status_signature,
            &wrong_digest,
        ),
        test_signed(
            &issuer,
            &grant,
            &grant_signature,
            &status,
            &status_signature,
            &wrong_floor,
        ),
        test_signed(
            &issuer,
            &grant,
            &grant_signature,
            &status,
            &status_signature,
            &expired,
        ),
        test_signed(
            &issuer,
            &grant,
            &grant_signature,
            &revoked_status,
            &revoked_signature,
            &revoked_context,
        ),
    ];
    for rejected in negatives {
        let (guard, dropped, order) = make_guard();
        assert!(matches!(
            SelectedRuntime::start_host_controlled(
                make_host_bundle(),
                &rejected,
                guard,
                config,
                limits()
            ),
            Err(RuntimeError::Unavailable)
        ));
        assert!(dropped.load(Ordering::SeqCst));
        assert!(order.load(Ordering::SeqCst));
        assert_eq!(registry.budget_status().unwrap().used_bytes, baseline);
    }
    for rejected_config in [
        Configuration {
            device: Device::Gpu,
            ..config
        },
        Configuration {
            threads: 16,
            ..config
        },
    ] {
        let (guard, dropped, order) = make_guard();
        assert!(
            SelectedRuntime::start_host_controlled(
                make_host_bundle(),
                &signed,
                guard,
                rejected_config,
                limits()
            )
            .is_err()
        );
        assert!(dropped.load(Ordering::SeqCst));
        assert!(order.load(Ordering::SeqCst));
        assert_eq!(registry.budget_status().unwrap().used_bytes, baseline);
    }
    #[cfg(target_os = "linux")]
    let retry = native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed).unwrap();
    #[cfg(windows)]
    let retry =
        native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed, &root).unwrap();
    let native_preparation::NativeBundleInner {
        models,
        prompt_833,
        prompt_1234,
        spam_head,
        phishing_head,
        spam_calibration,
        phishing_calibration,
        binding,
        slot,
    } = retry.into_inner().unwrap();
    let bad = AdmittedSelectedBundle {
        provider_833: test_model(models.provider_833(), Some(prompt_833)),
        provider_1234: test_model(models.provider_1234(), Some(prompt_1234)),
        base_encoder: test_model(models.base_encoder(), None),
        spam_head,
        phishing_head,
        spam_calibration,
        phishing_calibration,
        language: "not-the-bound-language".into(),
        execution_binding: binding,
        preparation_slot: Some(slot),
    };
    drop(models);
    assert!(matches!(
        SelectedRuntime::start(bad, Configuration::default(), limits()),
        Err(RuntimeError::Unavailable)
    ));
    #[cfg(target_os = "linux")]
    let after_failure =
        native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed).unwrap();
    #[cfg(windows)]
    let after_failure =
        native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed, &root).unwrap();
    let inner = after_failure.into_inner().unwrap();
    let slot = Arc::clone(&inner.slot);
    drop(inner);
    let (entered_tx, entered_rx) = mpsc::sync_channel(1);
    let (release_tx, release_rx) = mpsc::channel();
    let budget = Arc::new(Budget::default());
    let monitored_budget = Arc::clone(&budget);
    let held = SelectedRuntime::start_inner(
        move || {
            let mut value = components(
                Arc::new(Mutex::new(Vec::new())),
                Arc::new(AtomicBool::new(true)),
                Arc::new(AtomicUsize::new(0)),
                false,
            );
            value._preparation_slot = Some(slot);
            let old = value.base_encoder.take().unwrap();
            value.base_encoder = Some(Box::new(DelayedDropModel {
                model: old,
                entered: entered_tx,
                release: release_rx,
            }));
            Ok(value)
        },
        Configuration::default(),
        limits(),
        budget,
    )
    .unwrap();
    drop(held);
    entered_rx.recv_timeout(Duration::from_secs(5)).unwrap();
    #[cfg(target_os = "linux")]
    assert!(matches!(
        native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed),
        Err(RegistryError::Conflict)
    ));
    #[cfg(windows)]
    assert!(matches!(
        native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed, &root),
        Err(RegistryError::Conflict)
    ));
    release_tx.send(()).unwrap();
    let deadline = Instant::now() + Duration::from_secs(10);
    while monitored_budget.0.lock().unwrap().sessions != 0 && Instant::now() < deadline {
        thread::sleep(Duration::from_millis(10));
    }
    assert_eq!(monitored_budget.0.lock().unwrap().sessions, 0);
    #[cfg(target_os = "linux")]
    let final_retry =
        native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed).unwrap();
    #[cfg(windows)]
    let final_retry =
        native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed, &root).unwrap();
    drop(final_retry);

    // Construct synthetic bundles only within this test. Breaking a later
    // path forces the real native loader to unwind already opened models.
    let make_legacy_bundle = || {
        #[cfg(target_os = "linux")]
        let bundle =
            native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed).unwrap();
        #[cfg(windows)]
        let bundle =
            native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed, &root)
                .unwrap();
        let inner = bundle.into_inner().unwrap();
        #[cfg(target_os = "linux")]
        let weak = [
            Arc::downgrade(&inner.models.provider_833()._lease),
            Arc::downgrade(&inner.models.provider_1234()._lease),
            Arc::downgrade(&inner.models.base_encoder()._lease),
        ];
        #[cfg(windows)]
        let weak = [
            Arc::downgrade(inner.models.provider_833()),
            Arc::downgrade(inner.models.provider_1234()),
            Arc::downgrade(inner.models.base_encoder()),
        ];
        let native_preparation::NativeBundleInner {
            models,
            prompt_833,
            prompt_1234,
            spam_head,
            phishing_head,
            spam_calibration,
            phishing_calibration,
            binding,
            slot,
        } = inner;
        let result = AdmittedSelectedBundle {
            provider_833: test_model(models.provider_833(), Some(prompt_833)),
            provider_1234: test_model(models.provider_1234(), Some(prompt_1234)),
            base_encoder: test_model(models.base_encoder(), None),
            spam_head,
            phishing_head,
            spam_calibration,
            phishing_calibration,
            language: candidate.language().to_owned(),
            execution_binding: binding,
            preparation_slot: Some(slot),
        };
        (result, weak)
    };
    let missing = root.join("fdec-026-deliberately-missing-model");
    assert!(!missing.exists());
    for failed_role in [2, 3] {
        let (mut bundle, weak) = make_legacy_bundle();
        let target = if failed_role == 2 {
            &mut bundle.provider_1234
        } else {
            &mut bundle.base_encoder
        };
        target.path = missing.clone();
        #[cfg(windows)]
        {
            target.windows_snapshot = None;
        }
        let load_count = Arc::new(AtomicUsize::new(0));
        let worker_count = Arc::clone(&load_count);
        assert!(matches!(
            SelectedRuntime::start_inner_bound_controlled(
                move |shutdown| SelectedRuntime::load_components_with(
                    bundle,
                    config,
                    shutdown,
                    |model, config| {
                        worker_count.fetch_add(1, Ordering::SeqCst);
                        inference::load(model, config)
                    }
                ),
                config,
                Limits::new(1, Duration::from_secs(3), Duration::from_secs(60)).unwrap(),
                Arc::clone(GLOBAL_BUDGET.get().unwrap()),
                None,
            ),
            Err(RuntimeError::Unavailable)
        ));
        assert_eq!(load_count.load(Ordering::SeqCst), failed_role);
        let deadline = Instant::now() + Duration::from_secs(30);
        while (weak.iter().any(|lease| lease.upgrade().is_some())
            || GLOBAL_BUDGET.get().unwrap().0.lock().unwrap().sessions != 0)
            && Instant::now() < deadline
        {
            thread::sleep(Duration::from_millis(10));
        }
        assert!(weak.iter().all(|lease| lease.upgrade().is_none()));
        assert_eq!(GLOBAL_BUDGET.get().unwrap().0.lock().unwrap().sessions, 0);
        let (retry, _) = make_legacy_bundle();
        drop(retry);
    }

    // These synthetic signatures do not establish trusted admission.
    let make_transfer = || {
        #[cfg(target_os = "linux")]
        let bundle =
            native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed).unwrap();
        #[cfg(windows)]
        let bundle =
            native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed, &root)
                .unwrap();
        let transfer = bundle.into_rechecked_transfer(&signed).unwrap();
        let inner = transfer.checked_inner().unwrap();
        #[cfg(target_os = "linux")]
        let weak = [
            Arc::downgrade(&inner.models.provider_833()._lease),
            Arc::downgrade(&inner.models.provider_1234()._lease),
            Arc::downgrade(&inner.models.base_encoder()._lease),
        ];
        #[cfg(windows)]
        let weak = [
            Arc::downgrade(inner.models.provider_833()),
            Arc::downgrade(inner.models.provider_1234()),
            Arc::downgrade(inner.models.base_encoder()),
        ];
        (transfer, weak)
    };
    // A missing requested role is rejected before any loader call, even when
    // an earlier role was staged. The candidate itself remains complete.
    let staged = SelectedModelProfile::new(true, false, false).unwrap();
    let requested = SelectedModelProfile::new(true, true, false).unwrap();
    #[cfg(target_os = "linux")]
    let bundle = native_preparation::PreliminaryNativeBundle::prepare_with_profile(
        &candidate, &signed, staged,
    )
    .unwrap();
    #[cfg(windows)]
    let bundle = native_preparation::PreliminaryNativeBundle::prepare_with_profile(
        &candidate, &signed, &root, staged,
    )
    .unwrap();
    let transfer = bundle.into_rechecked_transfer(&signed).unwrap();
    let mut attempted = 0;
    let missing = SelectedRuntime::load_rechecked_components_with_profile(
        RetainedWorkerOwner::new(transfer, Box::new(())),
        config,
        &AtomicBool::new(false),
        |_, _| {
            attempted += 1;
            Err(InferenceError::BackendUnavailable)
        },
        requested,
    );
    assert!(matches!(missing, Err(InferenceError::ModelUnavailable)));
    assert_eq!(attempted, 0);

    // A smaller running subset of a staged profile is allowed and routes only
    // its chosen role; the bound worker still identifies the running profile.
    let staged = SelectedModelProfile::new(true, true, false).unwrap();
    let requested = SelectedModelProfile::new(false, true, false).unwrap();
    #[cfg(target_os = "linux")]
    let bundle = native_preparation::PreliminaryNativeBundle::prepare_with_profile(
        &candidate, &signed, staged,
    )
    .unwrap();
    #[cfg(windows)]
    let bundle = native_preparation::PreliminaryNativeBundle::prepare_with_profile(
        &candidate, &signed, &root, staged,
    )
    .unwrap();
    let transfer = bundle.into_rechecked_transfer(&signed).unwrap();
    let seen = Arc::new(Mutex::new(Vec::new()));
    let mut attempted = 0;
    let mut selected = SelectedRuntime::load_rechecked_components_with_profile(
        RetainedWorkerOwner::new(transfer, Box::new(())),
        config,
        &AtomicBool::new(false),
        |_, _| {
            attempted += 1;
            Ok(Box::new(Fake {
                role: 2,
                seen: Arc::clone(&seen),
                gate: Arc::new(AtomicBool::new(true)),
                entered: Arc::new(AtomicUsize::new(0)),
                invalid: false,
            }) as Box<dyn Model>)
        },
        requested,
    )
    .unwrap();
    assert_eq!(attempted, 1);
    assert_eq!(selected.profile(), Ok(requested));
    let outcome = selected
        .classify(
            &email("First"),
            Settings::new(1).unwrap(),
            &Control::new(Instant::now() + Duration::from_secs(10)),
        )
        .unwrap();
    assert_eq!(outcome.general.topics(), &[Topic::Work]);
    drop(selected);

    // The host-controlled retained path must honor every role subset too.
    // The loader is deliberately synthetic; protected snapshots and signed
    // observations are real test fixtures, not a production admission.
    for mask in 1u8..8 {
        let profile =
            SelectedModelProfile::new(mask & 1 != 0, mask & 2 != 0, mask & 4 != 0).unwrap();
        let expected: Vec<u8> = (1..=3)
            .filter(|role| mask & (1 << (role - 1)) != 0)
            .collect();
        let (transfer, weak) = make_transfer();
        let owner = RetainedWorkerOwner::new(transfer, Box::new(()));
        let seen = Arc::new(Mutex::new(Vec::new()));
        let mut loaded = Vec::new();
        let mut selected = SelectedRuntime::load_rechecked_components_with_profile(
            owner,
            config,
            &AtomicBool::new(false),
            |_, _| {
                let role = expected[loaded.len()];
                loaded.push(role);
                Ok(Box::new(Fake {
                    role,
                    seen: Arc::clone(&seen),
                    gate: Arc::new(AtomicBool::new(true)),
                    entered: Arc::new(AtomicUsize::new(0)),
                    invalid: false,
                }) as Box<dyn Model>)
            },
            profile,
        )
        .unwrap();
        assert_eq!(loaded, expected);
        assert_eq!(selected.profile(), Ok(profile));
        let result = selected
            .classify(
                &email("First"),
                Settings::new(1).unwrap(),
                &Control::new(Instant::now() + Duration::from_secs(10)),
            )
            .unwrap();
        assert_eq!(result.general_available(), mask & 3 != 0);
        if mask & 4 == 0 {
            assert_eq!(
                result.spam,
                Decision::Abstained(crate::schema::calibration::Abstention::Unsupported)
            );
            assert_eq!(
                result.phishing,
                Decision::Abstained(crate::schema::calibration::Abstention::Unsupported)
            );
        }
        assert_eq!(
            seen.lock()
                .unwrap()
                .iter()
                .map(|(role, _)| *role)
                .collect::<Vec<_>>(),
            expected
        );
        drop(selected);
        assert!(weak.iter().all(|lease| lease.upgrade().is_none()));
    }
    // Exercise both retained security heads with deterministic synthetic models.
    let (transfer, _) = make_transfer();
    let mut classified = components(
        Arc::new(Mutex::new(Vec::new())),
        Arc::new(AtomicBool::new(true)),
        Arc::new(AtomicUsize::new(0)),
        false,
    );
    classified.security =
        SecuritySource::Retained(Box::new(RetainedWorkerOwner::new(transfer, Box::new(()))));
    let result = classified
        .classify(
            &email("First"),
            Settings::new(1).unwrap(),
            &Control::new(Instant::now() + Duration::from_secs(10)),
        )
        .unwrap();
    assert_eq!(result.spam, Decision::Flagged);
    assert_eq!(result.phishing, Decision::Clear);
    drop(classified);

    let (mut transfer, _) = make_transfer();
    let bad_signature = [0_u8; 64];
    let bad_signed = SignedUseInputs {
        issuer_public_key: &issuer,
        grant_bytes: &grant,
        grant_signature: &grant_signature,
        status_bytes: &status,
        status_signature: &bad_signature,
        context: &context,
    };
    assert!(transfer.recheck(&bad_signed).is_err());
    assert!(
        SecuritySource::Retained(Box::new(RetainedWorkerOwner::new(transfer, Box::new(()))))
            .refs()
            .is_err()
    );

    // Reject invalid CPU selection and partial budget acquisition before a
    // worker starts, while still dropping the transfer before its guard.
    for rejected_config in [
        Configuration {
            device: Device::Gpu,
            ..config
        },
        Configuration {
            threads: 16,
            ..config
        },
    ] {
        let (transfer, weak) = make_transfer();
        let dropped = Arc::new(AtomicBool::new(false));
        let order = Arc::new(AtomicBool::new(false));
        let guard_weak = weak.clone();
        let owner = RetainedWorkerOwner::new(
            transfer,
            Box::new(QuotaGuard {
                dropped: Arc::clone(&dropped),
                released_after_snapshots: Arc::clone(&order),
                snapshots_gone: Box::new(move || {
                    guard_weak.iter().all(|lease| lease.upgrade().is_none())
                }),
            }),
        );
        let budget = Arc::new(Budget::default());
        assert!(
            SelectedRuntime::start_rechecked(owner, rejected_config, limits(), Arc::clone(&budget))
                .is_err()
        );
        assert!(dropped.load(Ordering::SeqCst));
        assert!(order.load(Ordering::SeqCst));
        assert_eq!(budget.0.lock().unwrap().sessions, 0);
    }

    for failed_role in [2, 3] {
        let (transfer, weak) = make_transfer();
        let guard_dropped = Arc::new(AtomicBool::new(false));
        let guard_order = Arc::new(AtomicBool::new(false));
        let guard_weak = weak.clone();
        let owner = RetainedWorkerOwner::new(
            transfer,
            Box::new(QuotaGuard {
                dropped: Arc::clone(&guard_dropped),
                released_after_snapshots: Arc::clone(&guard_order),
                snapshots_gone: Box::new(move || {
                    guard_weak.iter().all(|lease| lease.upgrade().is_none())
                }),
            }),
        );
        let load_count = Arc::new(AtomicUsize::new(0));
        let worker_count = Arc::clone(&load_count);
        assert!(matches!(
            SelectedRuntime::start_inner_bound_controlled(
                move |shutdown| SelectedRuntime::load_rechecked_components_with(
                    owner,
                    config,
                    shutdown,
                    |model, config| {
                        let role = worker_count.fetch_add(1, Ordering::SeqCst) + 1;
                        if role == failed_role {
                            return Err(InferenceError::ModelUnavailable);
                        }
                        inference::load(model, config)
                    }
                ),
                config,
                Limits::new(1, Duration::from_secs(3), Duration::from_secs(60)).unwrap(),
                Arc::clone(GLOBAL_BUDGET.get().unwrap()),
                None,
            ),
            Err(RuntimeError::Unavailable)
        ));
        assert_eq!(load_count.load(Ordering::SeqCst), failed_role);
        let deadline = Instant::now() + Duration::from_secs(30);
        while (weak.iter().any(|lease| lease.upgrade().is_some())
            || GLOBAL_BUDGET.get().unwrap().0.lock().unwrap().sessions != 0)
            && Instant::now() < deadline
        {
            thread::sleep(Duration::from_millis(10));
        }
        assert!(weak.iter().all(|lease| lease.upgrade().is_none()));
        assert!(guard_dropped.load(Ordering::SeqCst));
        assert!(guard_order.load(Ordering::SeqCst));
        assert_eq!(GLOBAL_BUDGET.get().unwrap().0.lock().unwrap().sessions, 0);
        let (retry, _) = make_transfer();
        drop(retry);
    }

    // A worker panic after one native load still unwinds model, transfer and
    // quota guard in order. This does not cover panic=abort or a hung backend.
    let (transfer, weak) = make_transfer();
    let dropped = Arc::new(AtomicBool::new(false));
    let order = Arc::new(AtomicBool::new(false));
    let guard_weak = weak.clone();
    let owner = RetainedWorkerOwner::new(
        transfer,
        Box::new(QuotaGuard {
            dropped: Arc::clone(&dropped),
            released_after_snapshots: Arc::clone(&order),
            snapshots_gone: Box::new(move || {
                guard_weak.iter().all(|lease| lease.upgrade().is_none())
            }),
        }),
    );
    let budget = Arc::new(Budget::default());
    assert!(matches!(
        SelectedRuntime::start_inner_bound_controlled(
            move |shutdown| {
                let mut role = 0;
                SelectedRuntime::load_rechecked_components_with(
                    owner,
                    config,
                    shutdown,
                    |model, config| {
                        role += 1;
                        assert_ne!(role, 2, "synthetic loader panic");
                        inference::load(model, config)
                    },
                )
            },
            config,
            Limits::new(1, Duration::from_secs(3), Duration::from_secs(60)).unwrap(),
            Arc::clone(&budget),
            None
        ),
        Err(RuntimeError::Unavailable)
    ));
    let deadline = Instant::now() + Duration::from_secs(30);
    while budget.0.lock().unwrap().sessions != 0 && Instant::now() < deadline {
        thread::sleep(Duration::from_millis(10));
    }
    assert_eq!(budget.0.lock().unwrap().sessions, 0);
    assert!(dropped.load(Ordering::SeqCst));
    assert!(order.load(Ordering::SeqCst));

    // Pause startup while it owns a real protected bundle. A timeout must not
    // release the exclusive slot or CPU reservations before the worker exits.
    let (transfer, weak) = make_transfer();
    let (started_tx, started_rx) = mpsc::sync_channel(1);
    let (continue_tx, continue_rx) = mpsc::channel();
    let budget = Arc::new(Budget::default());
    let observed_budget = Arc::clone(&budget);
    let startup = thread::spawn(move || {
        SelectedRuntime::start_inner_bound_controlled(
            move |shutdown| {
                started_tx.send(()).unwrap();
                continue_rx.recv_timeout(Duration::from_secs(30)).unwrap();
                SelectedRuntime::load_rechecked_components(
                    RetainedWorkerOwner::new(transfer, Box::new(())),
                    config,
                    shutdown,
                )
            },
            config,
            Limits::new(1, Duration::from_secs(3), Duration::from_millis(200)).unwrap(),
            budget,
            None,
        )
    });
    started_rx.recv_timeout(Duration::from_secs(10)).unwrap();
    assert!(matches!(
        startup.join().unwrap(),
        Err(RuntimeError::Timeout)
    ));
    assert_eq!(observed_budget.0.lock().unwrap().sessions, 3);
    assert!(weak.iter().all(|lease| lease.upgrade().is_some()));
    #[cfg(target_os = "linux")]
    assert!(matches!(
        native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed),
        Err(RegistryError::Conflict)
    ));
    #[cfg(windows)]
    assert!(matches!(
        native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed, &root),
        Err(RegistryError::Conflict)
    ));
    continue_tx.send(()).unwrap();
    let deadline = Instant::now() + Duration::from_secs(30);
    while (weak.iter().any(|lease| lease.upgrade().is_some())
        || observed_budget.0.lock().unwrap().sessions != 0)
        && Instant::now() < deadline
    {
        thread::sleep(Duration::from_millis(10));
    }
    assert!(weak.iter().all(|lease| lease.upgrade().is_none()));
    assert_eq!(observed_budget.0.lock().unwrap().sessions, 0);
    let (retry, _) = make_transfer();
    drop(retry);

    // Let the real loader finish the first or second native model, then hold
    // it at that boundary until startup expires. No later model may be opened.
    for paused_role in [1, 2] {
        let (transfer, weak) = make_transfer();
        let guard_dropped = Arc::new(AtomicBool::new(false));
        let guard_order = Arc::new(AtomicBool::new(false));
        let guard_weak = weak.clone();
        let owner = RetainedWorkerOwner::new(
            transfer,
            Box::new(QuotaGuard {
                dropped: Arc::clone(&guard_dropped),
                released_after_snapshots: Arc::clone(&guard_order),
                snapshots_gone: Box::new(move || {
                    guard_weak.iter().all(|lease| lease.upgrade().is_none())
                }),
            }),
        );
        let (started_tx, started_rx) = mpsc::sync_channel(1);
        let (continue_tx, continue_rx) = mpsc::channel();
        let load_count = Arc::new(AtomicUsize::new(0));
        let worker_count = Arc::clone(&load_count);
        let budget = Arc::new(Budget::default());
        let observed_budget = Arc::clone(&budget);
        let startup = thread::spawn(move || {
            SelectedRuntime::start_inner_bound_controlled(
                move |shutdown| {
                    SelectedRuntime::load_rechecked_components_with(
                        owner,
                        config,
                        shutdown,
                        |model, config| {
                            let role = worker_count.fetch_add(1, Ordering::SeqCst) + 1;
                            let loaded = inference::load(model, config)?;
                            if role == paused_role {
                                started_tx.send(()).unwrap();
                                continue_rx.recv_timeout(Duration::from_secs(40)).unwrap();
                            }
                            Ok(loaded)
                        },
                    )
                },
                config,
                Limits::new(1, Duration::from_secs(3), Duration::from_secs(10)).unwrap(),
                budget,
                None,
            )
        });
        started_rx.recv_timeout(Duration::from_secs(15)).unwrap();
        assert!(matches!(
            startup.join().unwrap(),
            Err(RuntimeError::Timeout)
        ));
        assert_eq!(load_count.load(Ordering::SeqCst), paused_role);
        assert_eq!(observed_budget.0.lock().unwrap().sessions, 3);
        assert!(!guard_dropped.load(Ordering::SeqCst));
        assert!(weak.iter().all(|lease| lease.upgrade().is_some()));
        #[cfg(target_os = "linux")]
        assert!(matches!(
            native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed),
            Err(RegistryError::Conflict)
        ));
        #[cfg(windows)]
        assert!(matches!(
            native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed, &root),
            Err(RegistryError::Conflict)
        ));
        continue_tx.send(()).unwrap();
        let deadline = Instant::now() + Duration::from_secs(30);
        while (weak.iter().any(|lease| lease.upgrade().is_some())
            || observed_budget.0.lock().unwrap().sessions != 0)
            && Instant::now() < deadline
        {
            thread::sleep(Duration::from_millis(10));
        }
        assert!(weak.iter().all(|lease| lease.upgrade().is_none()));
        assert!(guard_dropped.load(Ordering::SeqCst));
        assert!(guard_order.load(Ordering::SeqCst));
        assert_eq!(observed_budget.0.lock().unwrap().sessions, 0);
        assert_eq!(load_count.load(Ordering::SeqCst), paused_role);
        let (retry, _) = make_transfer();
        drop(retry);
    }
    drop(candidate);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    assert_eq!(registry.view().unwrap().revision(), 0);
}
