use super::*;
use crate::models::selected::manifest::shared::quantized::QuantizedPrepared;
use crate::runtime::selected::SharedRequestError;

type Documents = (Vec<u8>, Vec<u8>, Vec<u8>);

struct Reset;
impl Drop for Reset {
    fn drop(&mut self) {
        crate::inference::test_shared_output(false);
        SelectedRuntime::test_forge_identity_at(0);
    }
}

fn capture_source(
    docs: Arc<std::sync::Mutex<Option<Documents>>>,
) -> impl FnOnce(Vec<u8>, Vec<u8>, Vec<u8>) -> Source {
    move |bytes, description, record| {
        *docs.lock().unwrap() = Some((bytes.clone(), description.clone(), record.clone()));
        good_source(bytes, description, record)
    }
}

fn candidate(
    cache: &Cache,
    registry: &SelectedRegistry,
    docs: &Documents,
    mask: u8,
) -> QuantizedPrepared {
    let (bytes, description, record) = docs;
    let selected =
        ManifestSelection::from_authenticated_manifest(bytes, &KEY, description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, bytes).unwrap();
    let original = signed_use(bytes, description);
    let derivative = derivative_use(record, description);
    let result = shared
        .prepare_quantized(
            registry,
            description,
            &original.inputs(),
            &derivative.inputs(),
            record,
            profile(mask),
        )
        .unwrap();
    assert!(cache.root.exists());
    result
}

#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_quantized_bound_profiles_and_current_candidate() {
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    for mask in 1..8 {
        let docs = Arc::new(std::sync::Mutex::new(None));
        let (mut cache, registry, dropped, released, result) = start(
            mask,
            true,
            capture_source(Arc::clone(&docs)),
            Duration::from_secs(60),
        );
        let runtime = result.unwrap();
        let exact = input("alpha beta");
        let mut request = runtime
            .submit_quantized_bound(input("alpha beta"), Settings::new(1).unwrap(), true)
            .unwrap();
        let receipt = request.take_receipt().unwrap();
        assert!(request.take_receipt().is_none());
        let bound = receipt.bind(request.wait().unwrap(), &exact).unwrap();
        assert!(bound.classification().is_ok());
        let docs = docs.lock().unwrap().take().unwrap();
        let original = signed_use(&docs.0, &docs.1);
        let derivative = derivative_use(&docs.2, &docs.1);
        let mut same = candidate(&cache, &registry, &docs, mask);
        bound
            .recheck_candidate(&mut same, &original.inputs(), &derivative.inputs())
            .unwrap();
        if mask == 1 {
            for grant in ["a", "b"] {
                let mut revoked_original = signed_use(&docs.0, &docs.1);
                let mut revoked_derivative = derivative_use(&docs.2, &docs.1);
                set_revoked(&mut revoked_original, &mut revoked_derivative, grant);
                assert!(
                    bound
                        .recheck_candidate(
                            &mut same,
                            &revoked_original.inputs(),
                            &revoked_derivative.inputs()
                        )
                        .is_err()
                );
                assert!(same.checked().is_err());
                bound
                    .recheck_candidate(&mut same, &original.inputs(), &derivative.inputs())
                    .unwrap();
            }
        }
        drop(same);
        if mask == 1 {
            let mut other_profile = candidate(&cache, &registry, &docs, 2);
            assert!(
                bound
                    .recheck_candidate(&mut other_profile, &original.inputs(), &derivative.inputs())
                    .is_err()
            );
            assert!(other_profile.checked().is_err());
            drop(other_profile);
            // A separately signed technical Q5_K derivative is valid in its
            // own right but cannot match the Q8 worker's bound result.
            let q5 = fs::read(std::env::var_os("FDEC_TEST_Q5K_1024").expect("technical Q5 path"))
                .unwrap();
            assert_eq!(
                format!("{:x}", Sha256::digest(&q5)),
                "82375ce4e708eac9cb5e33c70872a0b2a724b3db6b60d8b5df13a071c7b6b9da"
            );
            let digest = cache.put("gguf", &q5);
            let mut record: serde_json::Value = serde_json::from_slice(&docs.2).unwrap();
            record["derivative"] = json!({"sha256":digest.to_hex(),"size":q5.len()});
            record["format"] = json!("Q5_K_M");
            let other_docs = (
                docs.0.clone(),
                docs.1.clone(),
                serde_json::to_vec(&record).unwrap(),
            );
            let other_use = derivative_use(&other_docs.2, &other_docs.1);
            let mut other = candidate(&cache, &registry, &other_docs, 1);
            assert!(other.checked().is_ok());
            assert!(
                bound
                    .recheck_candidate(&mut other, &original.inputs(), &other_use.inputs())
                    .is_err()
            );
            assert!(other.checked().is_err());
            drop(other);
        }
        drop(runtime);
        wait_for(&dropped);
        wait_for_budget(0);
        assert!(released.load(Ordering::Acquire));
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_quantized_bound_receipt_and_input_are_unique() {
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    let (_cache, registry, dropped, released, result) =
        start(1, true, good_source, Duration::from_secs(60));
    let runtime = result.unwrap();
    let truncated = from_fields(
        "fixture",
        "abcdef",
        BodyFormat::Plain,
        EmailLimits {
            body_chars: 3,
            ..EmailLimits::default()
        },
    )
    .unwrap();
    assert!(truncated.body_truncated());
    assert!(matches!(
        runtime.submit_quantized_bound(truncated, Settings::new(1).unwrap(), true),
        Err(RuntimeError::InputRejected)
    ));
    assert!(matches!(
        runtime.submit_quantized_bound(input(&"a".repeat(17_000)), Settings::new(1).unwrap(), true),
        Err(RuntimeError::InputRejected)
    ));
    let mut a = runtime
        .submit_quantized_bound(input("same"), Settings::new(1).unwrap(), true)
        .unwrap();
    let receipt_a = a.take_receipt().unwrap();
    let result_a = a.wait().unwrap();
    let mut b = runtime
        .submit_quantized_bound(input("same"), Settings::new(1).unwrap(), true)
        .unwrap();
    let receipt_b = b.take_receipt().unwrap();
    let result_b = b.wait().unwrap();
    assert!(matches!(
        receipt_a.bind(result_b, &input("same")),
        Err(RuntimeError::InputRejected)
    ));
    assert!(matches!(
        receipt_b.bind(result_a, &input("same")),
        Err(RuntimeError::InputRejected)
    ));
    let mut changed = runtime
        .submit_quantized_bound(input("same"), Settings::new(1).unwrap(), true)
        .unwrap();
    let receipt = changed.take_receipt().unwrap();
    assert!(matches!(
        receipt.bind(changed.wait().unwrap(), &input("samf")),
        Err(RuntimeError::InputRejected)
    ));
    let legacy = runtime
        .submit(input("same"), Settings::new(1).unwrap())
        .unwrap();
    assert!(matches!(
        legacy.wait_bound_classification(),
        Err(RuntimeError::Unavailable)
    ));
    drop(runtime);
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_quantized_bound_adaptive_restore_and_context_failure() {
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    let long = "alpha ".repeat(1400);
    let (_cache, registry, dropped, released, result) = start_adaptive(1, good_source, 1024, 2048);
    let runtime = result.unwrap();
    let exact = input(&long);
    let mut request = runtime
        .submit_quantized_bound(input(&long), Settings::new(1).unwrap(), true)
        .unwrap();
    let receipt = request.take_receipt().unwrap();
    assert!(receipt.bind(request.wait().unwrap(), &exact).is_ok());
    SelectedRuntime::test_forge_identity_at(5);
    let mut failed = runtime
        .submit_quantized_bound(input(&long), Settings::new(1).unwrap(), true)
        .unwrap();
    let _receipt = failed.take_receipt().unwrap();
    assert!(matches!(
        failed.wait(),
        Err(SharedRequestError::Runtime(
            RuntimeError::ClassificationFailed
        ))
    ));
    assert_eq!(SelectedRuntime::test_identity_pending(), 0);
    drop(runtime);
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    let (_cache, registry, dropped, released, result) =
        start(1, true, good_source, Duration::from_secs(60));
    let runtime = result.unwrap();
    let mut failed = runtime
        .submit_quantized_bound(input(&long), Settings::new(1).unwrap(), true)
        .unwrap();
    let _receipt = failed.take_receipt().unwrap();
    assert!(matches!(
        failed.wait(),
        Err(SharedRequestError::NativeContextLimit)
    ));
    drop(runtime);
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_quantized_bound_queue_cancel_deadline_and_revocations() {
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    let entered = Arc::new(AtomicBool::new(false));
    let release = Arc::new(AtomicBool::new(false));
    let source = {
        let entered = Arc::clone(&entered);
        let release = Arc::clone(&release);
        move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
            let calls = AtomicUsize::new(0);
            Box::new(move || {
                if calls.fetch_add(1, Ordering::SeqCst) == 2 {
                    entered.store(true, Ordering::Release);
                    while !release.load(Ordering::Acquire) {
                        std::thread::sleep(Duration::from_millis(5));
                    }
                }
                Ok(observation(&bytes, &description, &record, None))
            })
        }
    };
    let (_cache, registry, dropped, released, result) =
        start(1, true, source, Duration::from_secs(60));
    let runtime = result.unwrap();
    let mut first = runtime
        .submit_quantized_bound(input("alpha"), Settings::new(1).unwrap(), true)
        .unwrap();
    let _first_receipt = first.take_receipt().unwrap();
    wait_for(&entered);
    let mut second = runtime
        .submit_quantized_bound(input("beta"), Settings::new(1).unwrap(), true)
        .unwrap();
    let _second_receipt = second.take_receipt().unwrap();
    assert!(matches!(
        runtime.submit_quantized_bound(input("gamma"), Settings::new(1).unwrap(), true),
        Err(RuntimeError::Busy)
    ));
    first.cancellation_handle().unwrap().cancel();
    second.cancellation_handle().unwrap().cancel();
    assert!(matches!(
        first.wait(),
        Err(SharedRequestError::Runtime(RuntimeError::Cancelled))
    ));
    assert!(matches!(
        second.wait(),
        Err(SharedRequestError::Runtime(RuntimeError::Cancelled))
    ));
    assert!(!dropped.load(Ordering::Acquire));
    assert!(registry.budget_status().unwrap().used_bytes > 0);
    release.store(true, Ordering::Release);
    drop(runtime);
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);

    let entered = Arc::new(AtomicBool::new(false));
    let release = Arc::new(AtomicBool::new(false));
    let source = {
        let entered = Arc::clone(&entered);
        let release = Arc::clone(&release);
        move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
            let calls = AtomicUsize::new(0);
            Box::new(move || {
                if calls.fetch_add(1, Ordering::SeqCst) == 2 {
                    entered.store(true, Ordering::Release);
                    while !release.load(Ordering::Acquire) {
                        std::thread::sleep(Duration::from_millis(5));
                    }
                }
                Ok(observation(&bytes, &description, &record, None))
            })
        }
    };
    let config = Configuration {
        context_tokens: 1024,
        ..Configuration::default()
    };
    let (_cache, registry, dropped, released, result) = start_config_mode(
        1,
        true,
        source,
        Duration::from_secs(60),
        config,
        None,
        Duration::from_secs(2),
    );
    let runtime = result.unwrap();
    let request = runtime
        .submit_quantized_bound(input("alpha"), Settings::new(1).unwrap(), true)
        .unwrap();
    wait_for(&entered);
    assert!(matches!(
        request.wait(),
        Err(SharedRequestError::Runtime(RuntimeError::Timeout))
    ));
    assert!(!dropped.load(Ordering::Acquire));
    assert!(registry.budget_status().unwrap().used_bytes > 0);
    release.store(true, Ordering::Release);
    drop(runtime);
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);

    for grant in ["a", "b"] {
        let source = move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
            let calls = AtomicUsize::new(0);
            Box::new(move || {
                let index = calls.fetch_add(1, Ordering::SeqCst);
                Ok(observation(
                    &bytes,
                    &description,
                    &record,
                    (index == 4).then_some(grant),
                ))
            })
        };
        let (_cache, registry, dropped, released, result) =
            start(1, true, source, Duration::from_secs(60));
        let runtime = result.unwrap();
        let mut request = runtime
            .submit_quantized_bound(input("alpha"), Settings::new(1).unwrap(), true)
            .unwrap();
        let _receipt = request.take_receipt().unwrap();
        assert!(matches!(
            request.wait(),
            Err(SharedRequestError::Runtime(
                RuntimeError::ClassificationFailed
            ))
        ));
        drop(runtime);
        wait_for(&dropped);
        wait_for_budget(0);
        assert!(released.load(Ordering::Acquire));
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[test]
#[allow(unsafe_code)]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_quantized_bound_rejects_foreign_process_and_drops_without_locking() {
    unsafe extern "C" {
        fn fork() -> i32;
        fn waitpid(pid: i32, status: *mut i32, options: i32) -> i32;
        fn kill(pid: i32, signal: i32) -> i32;
        fn _exit(status: i32) -> !;
    }
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    let (_cache, registry, dropped, released, result) =
        start(1, true, good_source, Duration::from_secs(60));
    let runtime = result.unwrap();
    let mut request = runtime
        .submit_quantized_bound(input("alpha"), Settings::new(1).unwrap(), true)
        .unwrap();
    let receipt = request.take_receipt().unwrap();
    let bound = receipt
        .bind(request.wait().unwrap(), &input("alpha"))
        .unwrap();
    let pending = runtime
        .submit_quantized_bound(input("beta"), Settings::new(1).unwrap(), true)
        .unwrap();
    let lock = runtime.test_active_mutex();
    let held = lock.lock().unwrap();
    let child = unsafe { fork() };
    assert!(child >= 0);
    if child == 0 {
        let denied_result = matches!(bound.classification(), Err(RuntimeError::Unavailable));
        let denied_request = matches!(
            pending.wait(),
            Err(SharedRequestError::Runtime(RuntimeError::Unavailable))
        );
        drop(runtime);
        unsafe {
            _exit(if denied_result && denied_request {
                0
            } else {
                1
            })
        }
    }
    let deadline = Instant::now() + Duration::from_secs(10);
    let mut status = 0;
    loop {
        let waited = unsafe { waitpid(child, &mut status, 1) };
        if waited == child {
            break;
        }
        assert_eq!(waited, 0);
        if Instant::now() >= deadline {
            unsafe {
                kill(child, 9);
                waitpid(child, &mut status, 0);
            }
            panic!("fork binding test timed out");
        }
        std::thread::sleep(Duration::from_millis(10));
    }
    assert_eq!(status, 0);
    drop(held);
    drop(pending);
    drop(runtime);
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}
