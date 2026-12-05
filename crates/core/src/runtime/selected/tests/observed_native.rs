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
    let registry = SelectedRegistry::with_budget(&root, size + 1024, size * 8).unwrap();
    let candidate = Arc::new(
        selection
            .prepare_language_bound_preliminary_use(&registry, &description, &signed)
            .unwrap(),
    );
    // Isolate the intentional foreign-origin resource leak in a subprocess.
    // This simulates the PID mismatch; it is not a real fork qualification.
    const FOREIGN: &str = "FDEC_TEST_SIMULATED_FOREIGN_OWNER";
    if std::env::var_os(FOREIGN).is_some() {
        #[cfg(target_os = "linux")]
        let bundle =
            native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed).unwrap();
        #[cfg(windows)]
        let bundle =
            native_preparation::PreliminaryNativeBundle::prepare(&candidate, &signed, &root)
                .unwrap();
        let mut transfer = bundle.into_rechecked_transfer(&signed).unwrap();
        transfer.simulate_foreign_origin();
        let dropped = Arc::new(AtomicBool::new(false));
        let owner = RetainedWorkerOwner::new(
            transfer,
            Box::new(QuotaGuard {
                dropped: Arc::clone(&dropped),
                released_after_snapshots: Arc::new(AtomicBool::new(false)),
                snapshots_gone: Box::new(|| true),
            }),
        );
        assert!(matches!(
            SelectedRuntime::start_rechecked(
                owner,
                Configuration::default(),
                limits(),
                Arc::new(Budget::default())
            ),
            Err(RuntimeError::Unavailable)
        ));
        assert!(!dropped.load(Ordering::SeqCst));
        println!("FDEC_FOREIGN_OWNER_CHECK_EXECUTED_V1");
        return;
    }
    let mut child = std::process::Command::new(std::env::current_exe().unwrap())
        .args(["--exact", "runtime::selected::tests::observed_native::signed_snapshot_components_start_selected_cpu_runtime",
               "--ignored", "--test-threads=1", "--nocapture"])
        .env(FOREIGN, "1")
        .stdout(std::process::Stdio::piped())
        .stderr(std::process::Stdio::null())
        .spawn().unwrap();
    let child_deadline = Instant::now() + Duration::from_secs(30);
    loop {
        if let Some(status) = child.try_wait().unwrap() {
            assert!(status.success(), "foreign-origin subprocess failed");
            let mut output = String::new();
            std::io::Read::read_to_string(&mut child.stdout.take().unwrap(), &mut output).unwrap();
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
    drop(observation);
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
            let old = std::mem::replace(
                &mut value.base_encoder,
                Box::new(Fake {
                    role: 3,
                    seen: Arc::new(Mutex::new(Vec::new())),
                    gate: Arc::new(AtomicBool::new(true)),
                    entered: Arc::new(AtomicUsize::new(0)),
                    invalid: false,
                }),
            );
            value.base_encoder = Box::new(DelayedDropModel {
                model: old,
                entered: entered_tx,
                release: release_rx,
            });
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
