use super::*;
use crate::runtime::selected::QuantizedReceiptBoundClassification;

struct Reset;
impl Drop for Reset {
    fn drop(&mut self) {
        crate::inference::test_shared_output(false);
    }
}

fn bound(
    runtime: &SelectedRuntime,
    body: &str,
    strict: bool,
) -> QuantizedReceiptBoundClassification {
    let mut request = runtime
        .submit_quantized_bound(input(body), Settings::new(1).unwrap(), strict)
        .unwrap();
    let receipt = request.take_receipt().unwrap();
    receipt.bind(request.wait().unwrap(), &input(body)).unwrap()
}

fn invalid_signature(bytes: &[u8], description: &[u8], record: &[u8]) -> OwnedUsePair {
    let original = signed_use(bytes, description);
    let mut derivative = derivative_use(record, description);
    derivative.grant_signature = [0; 64];
    let owned = |use_doc: SyntheticUse| {
        OwnedSignedUse::new(
            use_doc.public_key,
            use_doc.grant,
            use_doc.grant_signature,
            use_doc.status,
            use_doc.status_signature,
            use_doc.context,
        )
        .unwrap()
    };
    OwnedUsePair::new(owned(original), owned(derivative))
}

#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_recheck_reuses_snapshots_and_session_for_every_profile() {
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    for mask in 1..8 {
        let samples = Arc::new(std::sync::Mutex::new(Vec::new()));
        let source = {
            let samples = Arc::clone(&samples);
            move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
                Box::new(move || {
                    samples.lock().unwrap().push((
                        std::thread::current().id(),
                        crate::inference::test_shared_live_counts(),
                    ));
                    Ok(observation(&bytes, &description, &record, None))
                })
            }
        };
        let (_cache, registry, dropped, released, result) =
            start(mask, true, source, Duration::from_secs(60));
        let runtime = result.unwrap();
        let result = bound(&runtime, "alpha beta", true);
        let used = registry.budget_status().unwrap().used_bytes;
        let permits = SelectedRuntime::test_shared_budget_usage();
        let live = crate::inference::test_shared_live_counts();
        let decode_calls = crate::inference::test_shared_generation_count();
        let before = samples.lock().unwrap().len();
        result
            .begin_worker_recheck(&runtime)
            .unwrap()
            .wait()
            .unwrap();
        let samples = samples.lock().unwrap();
        assert_eq!(samples.len(), before + 2);
        assert_eq!(samples[before].0, samples[0].0);
        assert_eq!(samples[before + 1].0, samples[0].0);
        assert_eq!(samples[before].1, live);
        assert_eq!(samples[before + 1].1, live);
        drop(samples);
        assert_eq!(registry.budget_status().unwrap().used_bytes, used);
        assert_eq!(SelectedRuntime::test_shared_budget_usage(), permits);
        assert_eq!(crate::inference::test_shared_live_counts(), live);
        assert_eq!(
            crate::inference::test_shared_generation_count(),
            decode_calls
        );
        drop(runtime);
        wait_for(&dropped);
        wait_for_budget(0);
        assert!(released.load(Ordering::Acquire));
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_recheck_rejects_foreign_worker_without_poisoning_it() {
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    let calls = Arc::new(AtomicUsize::new(0));
    let source_b = {
        let calls = Arc::clone(&calls);
        move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
            Box::new(move || {
                calls.fetch_add(1, Ordering::SeqCst);
                Ok(observation(&bytes, &description, &record, None))
            })
        }
    };
    // Both workers use identical technical weights, roles and signed inputs.
    let (_cache_a, registry_a, dropped_a, released_a, a) =
        start(1, true, good_source, Duration::from_secs(60));
    let a = a.unwrap();
    let (_cache_b, registry_b, dropped_b, released_b, b) =
        start(1, true, source_b, Duration::from_secs(60));
    let b = b.unwrap();
    let result_a = bound(&a, "alpha", true);
    let count = calls.load(Ordering::SeqCst);
    assert!(matches!(
        result_a.begin_worker_recheck(&b).unwrap().wait(),
        Err(RuntimeError::Unavailable)
    ));
    assert_eq!(calls.load(Ordering::SeqCst), count);
    let result_b = bound(&b, "beta", true);
    result_b.begin_worker_recheck(&b).unwrap().wait().unwrap();
    result_a.begin_worker_recheck(&a).unwrap().wait().unwrap();
    let mut ordinary = crate::runtime::selected::test_plain_runtime_for_recheck();
    assert!(matches!(
        result_a.begin_worker_recheck(&ordinary),
        Err(RuntimeError::Unavailable)
    ));
    ordinary.test_mark_shared_origin();
    assert!(matches!(
        result_a.begin_worker_recheck(&ordinary).unwrap().wait(),
        Err(RuntimeError::Unavailable)
    ));
    drop(ordinary);
    drop(a);
    drop(b);
    wait_for(&dropped_a);
    wait_for(&dropped_b);
    wait_for_budget(0);
    assert!(released_a.load(Ordering::Acquire));
    assert!(released_b.load(Ordering::Acquire));
    assert_eq!(registry_a.budget_status().unwrap().used_bytes, 0);
    assert_eq!(registry_b.budget_status().unwrap().used_bytes, 0);
}

fn start_q5() -> (
    Cache,
    Arc<SelectedRegistry>,
    Arc<AtomicBool>,
    Arc<AtomicBool>,
    Result<SelectedRuntime, RuntimeError>,
) {
    let (mut cache, description, bytes, record) = fixture_q8_wide();
    let q5 = fs::read(std::env::var_os("FDEC_TEST_Q5K_1024").expect("technical Q5 path")).unwrap();
    assert_eq!(
        format!("{:x}", Sha256::digest(&q5)),
        "82375ce4e708eac9cb5e33c70872a0b2a724b3db6b60d8b5df13a071c7b6b9da"
    );
    let digest = cache.put("gguf", &q5);
    let mut record: serde_json::Value = serde_json::from_slice(&record).unwrap();
    record["derivative"] = json!({"sha256":digest.to_hex(),"size":q5.len()});
    record["format"] = json!("Q5_K_M");
    drop(q5);
    let record = serde_json::to_vec(&record).unwrap();
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let original = signed_use(&bytes, &description);
    let derivative = derivative_use(&record, &description);
    let registry = Arc::new(
        SelectedRegistry::with_shared_linux_model_snapshots(
            &cache.root,
            256 * 1024 * 1024,
            512 * 1024 * 1024,
        )
        .unwrap(),
    );
    let prepared = shared
        .prepare_quantized(
            &registry,
            &description,
            &original.inputs(),
            &derivative.inputs(),
            &record,
            profile(1),
        )
        .unwrap();
    let dropped = Arc::new(AtomicBool::new(false));
    let released = Arc::new(AtomicBool::new(false));
    let guard = DropProbe {
        registry: Arc::clone(&registry),
        dropped: Arc::clone(&dropped),
        snapshots_released: Arc::clone(&released),
    };
    let result = SelectedRuntime::start_shared(
        prepared,
        good_source(bytes, description, record),
        Box::new(guard),
        Configuration {
            context_tokens: 1024,
            ..Configuration::default()
        },
        Limits::new(1, Duration::from_secs(60), Duration::from_secs(60)).unwrap(),
    );
    (cache, registry, dropped, released, result)
}

#[test]
#[ignore = "requires qualified 1024-wide technical Q5 and Q8 fixtures and synthetic adapters"]
fn shared_worker_recheck_accepts_q5_and_rejects_cross_format_worker() {
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    let (_cache_q8, registry_q8, dropped_q8, released_q8, q8) =
        start(1, true, good_source, Duration::from_secs(60));
    let q8 = q8.unwrap();
    let (_cache_q5, registry_q5, dropped_q5, released_q5, q5) = start_q5();
    let q5 = q5.unwrap();
    let result_q8 = bound(&q8, "alpha", true);
    let result_q5 = bound(&q5, "alpha", true);
    let used = registry_q5.budget_status().unwrap().used_bytes;
    let live = crate::inference::test_shared_live_counts();
    let decode_calls = crate::inference::test_shared_generation_count();
    assert!(matches!(
        result_q8.begin_worker_recheck(&q5).unwrap().wait(),
        Err(RuntimeError::Unavailable)
    ));
    assert!(matches!(
        result_q5.begin_worker_recheck(&q8).unwrap().wait(),
        Err(RuntimeError::Unavailable)
    ));
    result_q5.begin_worker_recheck(&q5).unwrap().wait().unwrap();
    result_q8.begin_worker_recheck(&q8).unwrap().wait().unwrap();
    assert_eq!(registry_q5.budget_status().unwrap().used_bytes, used);
    assert_eq!(crate::inference::test_shared_live_counts(), live);
    assert_eq!(
        crate::inference::test_shared_generation_count(),
        decode_calls
    );
    drop(q8);
    drop(q5);
    wait_for(&dropped_q8);
    wait_for(&dropped_q5);
    wait_for_budget(0);
    assert!(released_q8.load(Ordering::Acquire));
    assert!(released_q5.load(Ordering::Acquire));
    assert_eq!(registry_q8.budget_status().unwrap().used_bytes, 0);
    assert_eq!(registry_q5.budget_status().unwrap().used_bytes, 0);
}

#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_recheck_requires_current_stable_paired_observations() {
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    let mode = Arc::new(AtomicUsize::new(0));
    let index = Arc::new(AtomicUsize::new(0));
    let source = {
        let mode = Arc::clone(&mode);
        let index = Arc::clone(&index);
        move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
            Box::new(move || {
                let step = index.fetch_add(1, Ordering::SeqCst);
                Ok(match mode.load(Ordering::SeqCst) {
                    1 => observation(&bytes, &description, &record, Some("a")),
                    2 => observation(&bytes, &description, &record, Some("b")),
                    3 => observation_with_advanced_status(&bytes, &description, &record),
                    4 if step > 0 => {
                        observation_with_advanced_status(&bytes, &description, &record)
                    }
                    5 => observation_with_clock(
                        &bytes,
                        &description,
                        &record,
                        if step == 0 { 150 } else { 149 },
                        5,
                    ),
                    6 => observation_with_clock(
                        &bytes,
                        &description,
                        &record,
                        150,
                        if step == 0 { 5 } else { 4 },
                    ),
                    7 => invalid_signature(&bytes, &description, &record),
                    8 => observation_with_clock(&bytes, &description, &record, 180, 5),
                    9 => observation_with_clock(&bytes, &description, &record, 179, 5),
                    _ => observation(&bytes, &description, &record, None),
                })
            })
        }
    };
    let (_cache, registry, dropped, released, result) =
        start(1, true, source, Duration::from_secs(60));
    let runtime = result.unwrap();
    let result = bound(&runtime, "alpha", true);
    for rejected in [1, 2, 4, 5, 6, 7, 8] {
        index.store(0, Ordering::SeqCst);
        mode.store(rejected, Ordering::SeqCst);
        assert!(
            result
                .begin_worker_recheck(&runtime)
                .unwrap()
                .wait()
                .is_err()
        );
        index.store(0, Ordering::SeqCst);
        mode.store(0, Ordering::SeqCst);
        result
            .begin_worker_recheck(&runtime)
            .unwrap()
            .wait()
            .unwrap();
    }
    index.store(0, Ordering::SeqCst);
    mode.store(3, Ordering::SeqCst);
    result
        .begin_worker_recheck(&runtime)
        .unwrap()
        .wait()
        .unwrap();
    index.store(0, Ordering::SeqCst);
    mode.store(9, Ordering::SeqCst);
    result
        .begin_worker_recheck(&runtime)
        .unwrap()
        .wait()
        .unwrap();
    drop(runtime);
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

fn blocking_source(
    armed: Arc<AtomicBool>,
    entered: Arc<AtomicBool>,
    release: Arc<AtomicBool>,
) -> impl FnOnce(Vec<u8>, Vec<u8>, Vec<u8>) -> Source {
    move |bytes, description, record| {
        Box::new(move || {
            if armed.load(Ordering::Acquire) && !entered.swap(true, Ordering::AcqRel) {
                while !release.load(Ordering::Acquire) {
                    std::thread::sleep(Duration::from_millis(5));
                }
            }
            Ok(observation(&bytes, &description, &record, None))
        })
    }
}

#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_recheck_queue_cancel_timeout_and_shutdown_keep_owner() {
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    let armed = Arc::new(AtomicBool::new(false));
    let entered = Arc::new(AtomicBool::new(false));
    let release = Arc::new(AtomicBool::new(false));
    let (_cache, registry, dropped, released, result) = start(
        1,
        true,
        blocking_source(
            Arc::clone(&armed),
            Arc::clone(&entered),
            Arc::clone(&release),
        ),
        Duration::from_secs(60),
    );
    let runtime = result.unwrap();
    let result = bound(&runtime, "alpha", true);
    armed.store(true, Ordering::Release);
    let first = result.begin_worker_recheck(&runtime).unwrap();
    wait_for(&entered);
    let second = result.begin_worker_recheck(&runtime).unwrap();
    assert!(matches!(
        result.begin_worker_recheck(&runtime),
        Err(RuntimeError::Busy)
    ));
    first.cancellation_handle().unwrap().cancel();
    second.cancellation_handle().unwrap().cancel();
    assert!(matches!(first.wait(), Err(RuntimeError::Cancelled)));
    assert!(matches!(second.wait(), Err(RuntimeError::Cancelled)));
    assert!(!dropped.load(Ordering::Acquire));
    assert!(registry.budget_status().unwrap().used_bytes > 0);
    release.store(true, Ordering::Release);
    drop(runtime);
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);

    let armed = Arc::new(AtomicBool::new(false));
    let entered = Arc::new(AtomicBool::new(false));
    let release = Arc::new(AtomicBool::new(false));
    let config = Configuration {
        context_tokens: 1024,
        ..Configuration::default()
    };
    let (_cache, registry, dropped, released, result) = start_config_mode(
        1,
        true,
        blocking_source(
            Arc::clone(&armed),
            Arc::clone(&entered),
            Arc::clone(&release),
        ),
        Duration::from_secs(60),
        config,
        None,
        Duration::from_secs(2),
    );
    let runtime = result.unwrap();
    let result = bound(&runtime, "alpha", true);
    armed.store(true, Ordering::Release);
    let pending = result.begin_worker_recheck(&runtime).unwrap();
    wait_for(&entered);
    assert!(matches!(pending.wait(), Err(RuntimeError::Timeout)));
    assert!(!dropped.load(Ordering::Acquire));
    assert!(registry.budget_status().unwrap().used_bytes > 0);
    release.store(true, Ordering::Release);
    drop(runtime);
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);

    let armed = Arc::new(AtomicBool::new(false));
    let entered = Arc::new(AtomicBool::new(false));
    let release = Arc::new(AtomicBool::new(false));
    let (_cache, registry, dropped, released, result) = start(
        1,
        true,
        blocking_source(
            Arc::clone(&armed),
            Arc::clone(&entered),
            Arc::clone(&release),
        ),
        Duration::from_secs(60),
    );
    let runtime = result.unwrap();
    let result = bound(&runtime, "alpha", true);
    armed.store(true, Ordering::Release);
    let pending = result.begin_worker_recheck(&runtime).unwrap();
    wait_for(&entered);
    drop(runtime);
    assert!(matches!(pending.wait(), Err(RuntimeError::Cancelled)));
    assert!(!dropped.load(Ordering::Acquire));
    assert!(registry.budget_status().unwrap().used_bytes > 0);
    release.store(true, Ordering::Release);
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_recheck_after_adaptive_restore_uses_same_owner() {
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    let (_cache, registry, dropped, released, result) = start_adaptive(1, good_source, 1024, 2048);
    let runtime = result.unwrap();
    let result = bound(&runtime, &"alpha ".repeat(1400), true);
    let used = registry.budget_status().unwrap().used_bytes;
    let live = crate::inference::test_shared_live_counts();
    let permits = SelectedRuntime::test_shared_budget_usage();
    result
        .begin_worker_recheck(&runtime)
        .unwrap()
        .wait()
        .unwrap();
    assert_eq!(registry.budget_status().unwrap().used_bytes, used);
    assert_eq!(crate::inference::test_shared_live_counts(), live);
    assert_eq!(SelectedRuntime::test_shared_budget_usage(), permits);
    drop(runtime);
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[test]
#[allow(unsafe_code)]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_recheck_rejects_foreign_process_without_locking() {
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
    let result = bound(&runtime, "alpha", true);
    let pending = result.begin_worker_recheck(&runtime).unwrap();
    let lock = runtime.test_active_mutex();
    let held = lock.lock().unwrap();
    let child = unsafe { fork() };
    assert!(child >= 0);
    if child == 0 {
        let denied_new = matches!(
            result.begin_worker_recheck(&runtime),
            Err(RuntimeError::Unavailable)
        );
        let denied_wait = matches!(pending.wait(), Err(RuntimeError::Unavailable));
        drop(runtime);
        unsafe { _exit(if denied_new && denied_wait { 0 } else { 1 }) }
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
            panic!("fork recheck test timed out");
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
