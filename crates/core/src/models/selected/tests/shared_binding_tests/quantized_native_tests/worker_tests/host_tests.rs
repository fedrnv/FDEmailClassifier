use super::*;
use crate::runtime::selected::quantized_host_v1::{
    HostCandidate, HostReceiptBoundResult, HostRegistry, HostRequestError, HostSession, HostUsePair,
};

struct Reset;
impl Drop for Reset {
    fn drop(&mut self) {
        crate::inference::test_shared_output(false);
    }
}

fn start_host(
    mask: u8,
    q5: bool,
    adaptive: bool,
    revoked: Arc<AtomicUsize>,
) -> (Cache, Arc<HostRegistry>, HostSession) {
    start_host_with_timeout(mask, q5, adaptive, revoked, Duration::from_secs(120))
}

fn start_host_with_timeout(
    mask: u8,
    q5: bool,
    adaptive: bool,
    revoked: Arc<AtomicUsize>,
    timeout: Duration,
) -> (Cache, Arc<HostRegistry>, HostSession) {
    let (mut cache, description, bytes, mut record) = fixture_q8_wide();
    if q5 {
        let weight =
            fs::read(std::env::var_os("FDEC_TEST_Q5K_1024").expect("technical Q5 path")).unwrap();
        assert_eq!(
            format!("{:x}", Sha256::digest(&weight)),
            "82375ce4e708eac9cb5e33c70872a0b2a724b3db6b60d8b5df13a071c7b6b9da"
        );
        let digest = cache.put("gguf", &weight);
        let mut lineage: serde_json::Value = serde_json::from_slice(&record).unwrap();
        lineage["derivative"] = json!({"sha256": digest.to_hex(), "size": weight.len()});
        lineage["format"] = json!("Q5_K_M");
        record = serde_json::to_vec(&lineage).unwrap();
    }
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let original = signed_use(&bytes, &description);
    let derivative = derivative_use(&record, &description);
    let registry =
        Arc::new(HostRegistry::new(&cache.root, 256 * 1024 * 1024, 512 * 1024 * 1024).unwrap());
    let candidate = HostCandidate::prepare(
        &registry,
        &selected,
        &bytes,
        &description,
        &original.inputs(),
        &derivative.inputs(),
        &record,
        profile(mask),
    )
    .unwrap();
    let source = move || {
        let mut original = signed_use(&bytes, &description);
        let mut derivative = derivative_use(&record, &description);
        match revoked.load(Ordering::Acquire) {
            1 => set_revoked(&mut original, &mut derivative, "a"),
            2 => set_revoked(&mut original, &mut derivative, "b"),
            3 => {
                revoked.store(4, Ordering::Release);
                while revoked.load(Ordering::Acquire) == 4 {
                    std::thread::sleep(Duration::from_millis(5));
                }
            }
            _ => (),
        }
        HostUsePair::new(&original.inputs(), &derivative.inputs())
    };
    let small = Configuration {
        context_tokens: 1024,
        ..Configuration::default()
    };
    let limits = Limits::new(1, timeout, Duration::from_secs(60)).unwrap();
    let session = if adaptive {
        candidate.start_adaptive(
            source,
            Box::new(()),
            small,
            Configuration {
                context_tokens: 2048,
                ..small
            },
            limits,
        )
    } else {
        candidate.start(source, Box::new(()), small, limits)
    }
    .unwrap();
    (cache, registry, session)
}

fn bound(session: &HostSession, body: &str) -> HostReceiptBoundResult {
    let email = input(body);
    let mut request = session
        .submit(input(body), Settings::new(1).unwrap(), true)
        .unwrap();
    let receipt = request.take_receipt().unwrap();
    assert!(request.take_receipt().is_none());
    receipt.bind(request.wait().unwrap(), &email).unwrap()
}

#[test]
#[ignore = "requires technical Q5 and Q8 fixtures and synthetic adapters"]
fn shared_host_quantized_profiles_and_same_worker_recheck() {
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    for q5 in [false, true] {
        for mask in 1..8 {
            let (_cache, registry, session) =
                start_host(mask, q5, mask == 7, Arc::new(AtomicUsize::new(0)));
            let result = bound(&session, "alpha beta");
            result.classification().unwrap();
            let used = registry.budget_status().unwrap().used_bytes;
            let live = crate::inference::test_shared_live_counts();
            let generations = crate::inference::test_shared_generation_count();
            result.begin_recheck(&session).unwrap().wait().unwrap();
            assert_eq!(registry.budget_status().unwrap().used_bytes, used);
            assert_eq!(crate::inference::test_shared_live_counts(), live);
            assert_eq!(
                crate::inference::test_shared_generation_count(),
                generations
            );
            drop(session);
            wait_for_budget(0);
            assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
        }
    }
}

#[test]
#[ignore = "requires technical Q8 fixtures and synthetic adapters"]
fn shared_host_quantized_rejects_wrong_worker_and_input() {
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    let (_cache_a, _, a) = start_host(1, false, false, Arc::new(AtomicUsize::new(0)));
    let (_cache_b, _, b) = start_host(1, false, false, Arc::new(AtomicUsize::new(0)));
    let result = bound(&a, "alpha");
    assert!(matches!(
        result.begin_recheck(&b).unwrap().wait(),
        Err(RuntimeError::Unavailable)
    ));
    result.begin_recheck(&a).unwrap().wait().unwrap();
    let mut request = a
        .submit(input("alpha"), Settings::new(1).unwrap(), true)
        .unwrap();
    let receipt = request.take_receipt().unwrap();
    assert!(matches!(
        receipt.bind(request.wait().unwrap(), &input("beta")),
        Err(RuntimeError::InputRejected)
    ));
    let mut first = a
        .submit(input("same"), Settings::new(1).unwrap(), true)
        .unwrap();
    let first_receipt = first.take_receipt().unwrap();
    let first_result = first.wait().unwrap();
    let mut second = a
        .submit(input("same"), Settings::new(1).unwrap(), true)
        .unwrap();
    let second_receipt = second.take_receipt().unwrap();
    let second_result = second.wait().unwrap();
    assert!(matches!(
        first_receipt.bind(second_result, &input("same")),
        Err(RuntimeError::InputRejected)
    ));
    assert!(matches!(
        second_receipt.bind(first_result, &input("same")),
        Err(RuntimeError::InputRejected)
    ));
    drop(a);
    drop(b);
    wait_for_budget(0);
}

#[test]
#[ignore = "requires technical Q8 fixtures and synthetic adapters"]
fn shared_host_quantized_recheck_rejects_revoked_use() {
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    let revoked = Arc::new(AtomicUsize::new(0));
    let (_cache, _, session) = start_host(1, false, false, Arc::clone(&revoked));
    let result = bound(&session, "alpha");
    for mode in [1, 2] {
        revoked.store(mode, Ordering::Release);
        assert!(matches!(
            result.begin_recheck(&session).unwrap().wait(),
            Err(RuntimeError::ClassificationFailed)
        ));
    }
    revoked.store(0, Ordering::Release);
    result.begin_recheck(&session).unwrap().wait().unwrap();
    drop(session);
    wait_for_budget(0);
}

#[test]
#[ignore = "requires technical Q5 and Q8 fixtures and synthetic adapters"]
fn shared_host_quantized_adaptive_and_context_failure() {
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    let long = "alpha ".repeat(1400);
    for q5 in [false, true] {
        let (_cache, _, adaptive) = start_host(1, q5, true, Arc::new(AtomicUsize::new(0)));
        let result = bound(&adaptive, &long);
        result.begin_recheck(&adaptive).unwrap().wait().unwrap();
        drop(adaptive);
        wait_for_budget(0);
        let (_cache, _, fixed) = start_host(1, q5, false, Arc::new(AtomicUsize::new(0)));
        let request = fixed
            .submit(input(&long), Settings::new(1).unwrap(), true)
            .unwrap();
        assert!(matches!(
            request.wait(),
            Err(HostRequestError::NativeContextLimit)
        ));
        drop(fixed);
        wait_for_budget(0);
    }
}

#[test]
#[ignore = "requires technical Q8 fixtures and synthetic adapters"]
fn shared_host_quantized_queue_cancel_timeout_and_retention() {
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    for timeout in [false, true] {
        let mode = Arc::new(AtomicUsize::new(0));
        let (_cache, registry, session) = start_host_with_timeout(
            1,
            false,
            false,
            Arc::clone(&mode),
            if timeout {
                Duration::from_secs(2)
            } else {
                Duration::from_secs(60)
            },
        );
        mode.store(3, Ordering::Release);
        let first = session
            .submit(input("alpha"), Settings::new(1).unwrap(), true)
            .unwrap();
        let deadline = Instant::now() + Duration::from_secs(10);
        while mode.load(Ordering::Acquire) != 4 {
            assert!(Instant::now() < deadline);
            std::thread::sleep(Duration::from_millis(5));
        }
        if timeout {
            assert!(matches!(
                first.wait(),
                Err(HostRequestError::Runtime(RuntimeError::Timeout))
            ));
        } else {
            let second = session
                .submit(input("beta"), Settings::new(1).unwrap(), true)
                .unwrap();
            assert!(matches!(
                session.submit(input("gamma"), Settings::new(1).unwrap(), true),
                Err(RuntimeError::Busy)
            ));
            first.cancellation_handle().unwrap().cancel();
            second.cancellation_handle().unwrap().cancel();
            assert!(matches!(
                first.wait(),
                Err(HostRequestError::Runtime(RuntimeError::Cancelled))
            ));
            assert!(matches!(
                second.wait(),
                Err(HostRequestError::Runtime(RuntimeError::Cancelled))
            ));
        }
        assert!(registry.budget_status().unwrap().used_bytes > 0);
        mode.store(0, Ordering::Release);
        drop(session);
        wait_for_budget(0);
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[test]
#[allow(unsafe_code)]
#[ignore = "requires technical Q8 fixtures and synthetic adapters"]
fn shared_host_quantized_fork_start_does_not_drop_inherited_host_state() {
    unsafe extern "C" {
        fn fork() -> i32;
        fn waitpid(pid: i32, status: *mut i32, options: i32) -> i32;
        fn kill(pid: i32, signal: i32) -> i32;
        fn _exit(status: i32) -> !;
    }
    struct LockOnDrop(Arc<std::sync::Mutex<()>>);
    impl Drop for LockOnDrop {
        fn drop(&mut self) {
            let _guard = self.0.lock().unwrap();
        }
    }
    let (cache, description, bytes, record) = fixture_q8_wide();
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let original = signed_use(&bytes, &description);
    let derivative = derivative_use(&record, &description);
    let registry = HostRegistry::new(&cache.root, 256 * 1024 * 1024, 512 * 1024 * 1024).unwrap();
    let candidate = HostCandidate::prepare(
        &registry,
        &selected,
        &bytes,
        &description,
        &original.inputs(),
        &derivative.inputs(),
        &record,
        profile(1),
    )
    .unwrap();
    let lock = Arc::new(std::sync::Mutex::new(()));
    let held = lock.lock().unwrap();
    for adaptive in [false, true] {
        let child = unsafe { fork() };
        assert!(child >= 0);
        if child == 0 {
            let source_drop = LockOnDrop(Arc::clone(&lock));
            let source = move || {
                let _capture = &source_drop;
                Err(RegistryError::Unavailable)
            };
            let guard = Box::new(LockOnDrop(Arc::clone(&lock)));
            let small = Configuration {
                context_tokens: 1024,
                ..Configuration::default()
            };
            let limits = Limits::new(1, Duration::from_secs(10), Duration::from_secs(10)).unwrap();
            let result = if adaptive {
                candidate.start_adaptive(
                    source,
                    guard,
                    small,
                    Configuration {
                        context_tokens: 2048,
                        ..small
                    },
                    limits,
                )
            } else {
                candidate.start(source, guard, small, limits)
            };
            unsafe {
                _exit(if matches!(result, Err(RuntimeError::Unavailable)) {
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
                panic!("fork host start test timed out");
            }
            std::thread::sleep(Duration::from_millis(10));
        }
        assert_eq!(status, 0);
    }
    drop(held);
    drop(candidate);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}
