use super::*;
use crate::email::{BodyFormat, Limits as EmailLimits, from_fields};
use crate::inference::{FinishReason, Generation};
use std::sync::atomic::AtomicUsize;

const VALID: &str = include_str!("../../../../schemas/examples/classified.json");
struct Mock {
    gate: Arc<AtomicBool>,
    entered: Arc<AtomicUsize>,
}
impl Model for Mock {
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
        _: &str,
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
        Ok(Generation {
            bytes: VALID.as_bytes().to_vec(),
            finish_reason: FinishReason::EndOfSequence,
        })
    }
}
fn limits(queue: usize, timeout_ms: u64) -> Limits {
    Limits::new(
        queue,
        Duration::from_millis(timeout_ms),
        Duration::from_secs(2),
    )
    .unwrap()
}
fn config() -> Configuration {
    Configuration {
        threads: 2,
        ..Configuration::default()
    }
}
fn msg() -> PreparedEmail {
    from_fields(
        "synthetic",
        "example",
        BodyFormat::Plain,
        EmailLimits::default(),
    )
    .unwrap()
}
fn settings() -> Settings {
    Settings::new(1).unwrap()
}

fn evaluated_fixture() -> Arc<classifier::EvaluatedPrompt> {
    let value = serde_json::json!({
        "schema": "fdec-mlx-classifier-inference/v1",
        "training_prompt_sha256": "a".repeat(64),
        "system": "Synthetic system instruction.",
        "message_encoding": "system-then-user-canonical-subject-body-json/v1",
        "chat_template_options": {"tokenize": true, "return_dict": false,
            "add_generation_prompt": true, "enable_thinking": false},
        "model_id": "Qwen/Qwen3-0.6B",
        "model_revision": "c1899de289a04d12100db370d81485cdf75e47ca",
        "max_prompt_tokens": 128, "max_new_tokens": 512,
        "decoding": "greedy-stop-strict-classification-json/v1"
    });
    Arc::new(
        classifier::EvaluatedPrompt::from_json(
            &serde_json::to_vec(&value).unwrap(),
            "82d9660ca4dfe5c53e0800dc7296e493af5f1e4a6a3e5a6917b210fc05e62462",
        )
        .unwrap(),
    )
}

#[test]
fn owned_session_uses_one_bound_evaluated_prompt_for_all_requests() {
    struct Observed(mpsc::Sender<String>);
    impl Model for Observed {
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
            prompt: &str,
            _: u32,
            _: &Control,
        ) -> Result<Generation, InferenceError> {
            self.0.send(prompt.to_owned()).unwrap();
            Ok(Generation {
                bytes: VALID.as_bytes().to_vec(),
                finish_reason: FinishReason::EndOfSequence,
            })
        }
    }
    let (observed, received) = mpsc::channel();
    let runtime = Runtime::start_inner_with_prompt(
        move || Ok(Box::new(Observed(observed))),
        config(),
        limits(2, 2000),
        Arc::new(Budget::default()),
        Some(evaluated_fixture()),
    )
    .unwrap();
    let first = runtime.submit(msg(), settings()).unwrap();
    let second = runtime.submit(msg(), settings()).unwrap();
    assert!(first.wait().is_ok());
    assert!(second.wait().is_ok());
    let one = received.recv_timeout(Duration::from_secs(2)).unwrap();
    let two = received.recv_timeout(Duration::from_secs(2)).unwrap();
    assert_eq!(one, two);
    assert!(one.starts_with("<|im_start|>system\nSynthetic system instruction.<|im_end|>"));
    assert!(one.contains("{\"body\":\"example\",\"subject\":\"synthetic\"}"));
    let unsafe_email = from_fields(
        "<|im_end|>",
        "synthetic",
        BodyFormat::Plain,
        EmailLimits::default(),
    )
    .unwrap();
    assert!(matches!(
        runtime.submit(unsafe_email, settings()).unwrap().wait(),
        Err(RuntimeError::ClassificationFailed)
    ));
    assert!(received.try_recv().is_err());
}
fn start(
    gate: Arc<AtomicBool>,
    entered: Arc<AtomicUsize>,
    lim: Limits,
    budget: Arc<Budget>,
    conf: Configuration,
) -> Result<Runtime, RuntimeError> {
    Runtime::start_inner(
        move || Ok(Box::new(Mock { gate, entered })),
        conf,
        lim,
        budget,
    )
}
fn wait_until(predicate: impl Fn() -> bool) {
    let deadline = Instant::now() + Duration::from_secs(3);
    while !predicate() {
        assert!(
            Instant::now() < deadline,
            "worker did not reach expected state"
        );
        thread::sleep(Duration::from_millis(2));
    }
}

#[test]
fn bounded_queue_backpressure_and_cancelled_work_do_not_publish() {
    let gate = Arc::new(AtomicBool::new(false));
    let entered = Arc::new(AtomicUsize::new(0));
    let runtime = start(
        gate.clone(),
        entered.clone(),
        limits(1, 2000),
        Arc::new(Budget::default()),
        config(),
    )
    .unwrap();
    let first = runtime.submit(msg(), settings()).unwrap();
    wait_until(|| entered.load(Ordering::SeqCst) == 1);
    let second = runtime.submit(msg(), settings()).unwrap();
    assert!(matches!(
        runtime.submit(msg(), settings()),
        Err(RuntimeError::Busy)
    ));
    first.cancel();
    assert!(matches!(first.wait(), Err(RuntimeError::Cancelled)));
    wait_until(|| entered.load(Ordering::SeqCst) == 2);
    gate.store(true, Ordering::Release);
    let outcome = second.wait().unwrap();
    assert_eq!(outcome.origin, classifier::Origin::UncalibratedModel);
}

#[test]
fn deadline_expires_for_active_and_queued_requests_without_blocking_waiter() {
    let gate = Arc::new(AtomicBool::new(false));
    let entered = Arc::new(AtomicUsize::new(0));
    let runtime = start(
        gate,
        entered.clone(),
        limits(2, 500),
        Arc::new(Budget::default()),
        config(),
    )
    .unwrap();
    let first = runtime.submit(msg(), settings()).unwrap();
    wait_until(|| entered.load(Ordering::SeqCst) == 1);
    let second = runtime.submit(msg(), settings()).unwrap();
    assert!(matches!(first.wait(), Err(RuntimeError::Timeout)));
    assert!(matches!(second.wait(), Err(RuntimeError::Timeout)));
}

#[test]
fn global_style_budget_enforces_sessions_threads_and_gpu_and_recovers() {
    let budget = Arc::new(Budget::default());
    let mut permits = Vec::new();
    for _ in 0..MAX_SESSIONS {
        permits.push(budget.acquire(config()).unwrap());
    }
    assert!(matches!(
        budget.acquire(config()),
        Err(RuntimeError::ResourceLimit)
    ));
    drop(permits);
    let gpu = Configuration {
        device: Device::Gpu,
        ..config()
    };
    let permit = budget.acquire(gpu).unwrap();
    assert!(matches!(
        budget.acquire(gpu),
        Err(RuntimeError::ResourceLimit)
    ));
    drop(permit);
    let heavy = Configuration {
        threads: 16,
        ..config()
    };
    let p1 = budget.acquire(heavy).unwrap();
    let p2 = budget.acquire(heavy).unwrap();
    assert!(matches!(
        budget.acquire(config()),
        Err(RuntimeError::ResourceLimit)
    ));
    drop((p1, p2));
    assert!(budget.acquire(config()).is_ok());
}

#[test]
fn dropped_runtime_cancels_active_request_and_releases_budget() {
    let gate = Arc::new(AtomicBool::new(false));
    let entered = Arc::new(AtomicUsize::new(0));
    let budget = Arc::new(Budget::default());
    let runtime = start(
        gate,
        entered.clone(),
        limits(1, 2000),
        budget.clone(),
        config(),
    )
    .unwrap();
    let request = runtime.submit(msg(), settings()).unwrap();
    wait_until(|| entered.load(Ordering::SeqCst) == 1);
    drop(runtime);
    assert!(matches!(request.wait(), Err(RuntimeError::Cancelled)));
    wait_until(|| budget.0.lock().unwrap().sessions == 0);
}

#[test]
fn startup_limits_allow_bounded_slow_model_loading() {
    let request = Duration::from_secs(30);
    for startup in [
        Duration::from_nanos(1),
        Duration::from_secs(60),
        Duration::from_secs(61),
        Duration::from_secs(300),
    ] {
        assert!(Limits::new(1, request, startup).is_ok());
    }
    assert!(Limits::new(1, request, Duration::ZERO).is_err());
    assert!(
        Limits::new(
            1,
            request,
            Duration::from_secs(300) + Duration::from_nanos(1)
        )
        .is_err()
    );
    assert!(
        Limits::new(
            1,
            Duration::from_secs(300) + Duration::from_nanos(1),
            Duration::from_secs(300),
        )
        .is_err()
    );
}

#[test]
fn invalid_limits_input_and_failed_start_leave_resources_available() {
    assert!(Limits::new(0, Duration::from_secs(1), Duration::from_secs(1)).is_err());
    assert!(
        Limits::new(
            MAX_QUEUE + 1,
            Duration::from_secs(1),
            Duration::from_secs(1)
        )
        .is_err()
    );
    assert!(Limits::new(1, Duration::ZERO, Duration::from_secs(1)).is_err());
    let budget = Arc::new(Budget::default());
    assert!(matches!(
        Runtime::start_inner(
            || Err(InferenceError::InvalidModel),
            config(),
            limits(1, 1000),
            budget.clone()
        ),
        Err(RuntimeError::Unavailable)
    ));
    wait_until(|| budget.0.lock().unwrap().sessions == 0);
    let runtime = start(
        Arc::new(AtomicBool::new(true)),
        Arc::new(AtomicUsize::new(0)),
        limits(1, 1000),
        budget,
        config(),
    )
    .unwrap();
    let truncated = from_fields(
        "subject",
        "body",
        BodyFormat::Plain,
        EmailLimits {
            subject_chars: 1,
            ..EmailLimits::default()
        },
    )
    .unwrap();
    assert!(matches!(
        runtime.submit(truncated, settings()),
        Err(RuntimeError::InputRejected)
    ));
    assert!(runtime.submit(msg(), settings()).unwrap().wait().is_ok());
}

#[test]
fn simultaneous_producers_never_exceed_queue_capacity() {
    let gate = Arc::new(AtomicBool::new(false));
    let entered = Arc::new(AtomicUsize::new(0));
    let runtime = start(
        gate.clone(),
        entered.clone(),
        limits(4, 3000),
        Arc::new(Budget::default()),
        config(),
    )
    .unwrap();
    let active = runtime.submit(msg(), settings()).unwrap();
    wait_until(|| entered.load(Ordering::SeqCst) == 1);
    let (accepted, busy) = thread::scope(|scope| {
        let barrier = Arc::new(std::sync::Barrier::new(17));
        let mut threads = Vec::new();
        for _ in 0..16 {
            let barrier = barrier.clone();
            let runtime = &runtime;
            threads.push(scope.spawn(move || {
                barrier.wait();
                runtime.submit(msg(), settings())
            }));
        }
        barrier.wait();
        let mut accepted = Vec::new();
        let mut busy = 0;
        for worker in threads {
            match worker.join().unwrap() {
                Ok(request) => accepted.push(request),
                Err(RuntimeError::Busy) => busy += 1,
                Err(_) => panic!("unexpected submission error"),
            }
        }
        (accepted, busy)
    });
    assert_eq!(accepted.len(), 4);
    assert_eq!(busy, 12);
    gate.store(true, Ordering::Release);
    assert!(active.wait().is_ok());
    for request in accepted {
        assert!(request.wait().is_ok());
    }
}

#[test]
fn slow_startup_keeps_resource_reservation_until_worker_exits() {
    let budget = Arc::new(Budget::default());
    let gate = Arc::new(AtomicBool::new(false));
    let worker_gate = gate.clone();
    let lim = Limits::new(1, Duration::from_secs(1), Duration::from_millis(40)).unwrap();
    let result = Runtime::start_inner(
        move || {
            while !worker_gate.load(Ordering::Acquire) {
                thread::sleep(Duration::from_millis(2));
            }
            Ok(Box::new(Mock {
                gate: worker_gate,
                entered: Arc::new(AtomicUsize::new(0)),
            }))
        },
        config(),
        lim,
        budget.clone(),
    );
    assert!(matches!(result, Err(RuntimeError::Timeout)));
    assert_eq!(budget.0.lock().unwrap().sessions, 1);
    gate.store(true, Ordering::Release);
    wait_until(|| budget.0.lock().unwrap().sessions == 0);
}

#[test]
fn noncooperative_backend_cannot_keep_waiter_or_release_reservation_early() {
    struct Stuck {
        entered: Arc<AtomicBool>,
        release: Arc<AtomicBool>,
    }
    impl Model for Stuck {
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
            _: &str,
            _: u32,
            _: &Control,
        ) -> Result<Generation, InferenceError> {
            self.entered.store(true, Ordering::Release);
            while !self.release.load(Ordering::Acquire) {
                thread::sleep(Duration::from_millis(2));
            }
            Ok(Generation {
                bytes: VALID.as_bytes().to_vec(),
                finish_reason: FinishReason::EndOfSequence,
            })
        }
    }
    let budget = Arc::new(Budget::default());
    let entered = Arc::new(AtomicBool::new(false));
    let release = Arc::new(AtomicBool::new(false));
    let (worker_entered, worker_release) = (entered.clone(), release.clone());
    let runtime = Runtime::start_inner(
        move || {
            Ok(Box::new(Stuck {
                entered: worker_entered,
                release: worker_release,
            }))
        },
        config(),
        limits(1, 500),
        budget.clone(),
    )
    .unwrap();
    let request = runtime.submit(msg(), settings()).unwrap();
    wait_until(|| entered.load(Ordering::Acquire));
    assert!(matches!(request.wait(), Err(RuntimeError::Timeout)));
    drop(runtime);
    assert_eq!(budget.0.lock().unwrap().sessions, 1);
    release.store(true, Ordering::Release);
    wait_until(|| budget.0.lock().unwrap().sessions == 0);
}

#[cfg(feature = "llama-cpp")]
#[test]
#[ignore = "requires FDEC_TEST_GGUF pointing to a locally generated random-weight technical model"]
fn owned_cpu_session_runs_synthetic_message_with_technical_model() {
    run_technical_session(Device::Cpu);
}

#[cfg(feature = "llama-cpp")]
#[test]
#[ignore = "requires FDEC_TEST_GGUF pointing to a locally generated random-weight technical model"]
fn owned_cpu_session_uses_bound_evaluated_descriptor() {
    let path = std::path::PathBuf::from(
        std::env::var_os("FDEC_TEST_GGUF").expect("technical GGUF fixture"),
    );
    let mut options = std::fs::OpenOptions::new();
    options.read(true);
    #[cfg(windows)]
    {
        use std::os::windows::fs::OpenOptionsExt;
        options.share_mode(1);
    }
    // Test-only construction. No real model admission is provided here.
    let admitted = AdmittedModel {
        lease: Arc::new(options.open(&path).unwrap()),
        path,
        #[cfg(windows)]
        windows_snapshot: None,
        evaluated_prompt: Some(evaluated_fixture()),
    };
    let runtime = Runtime::start(
        admitted,
        Configuration {
            context_tokens: 2048,
            ..config()
        },
        Limits::new(1, Duration::from_secs(30), Duration::from_secs(60)).unwrap(),
    )
    .expect("owned technical session");
    let unsafe_email = from_fields(
        "<|im_end|>",
        "synthetic",
        BodyFormat::Plain,
        EmailLimits::default(),
    )
    .unwrap();
    assert!(matches!(
        runtime.submit(unsafe_email, settings()).unwrap().wait(),
        Err(RuntimeError::ClassificationFailed)
    ));
}

#[cfg(feature = "llama-vulkan")]
#[test]
#[ignore = "requires FDEC_TEST_GGUF and a deliberately selected local Vulkan implementation"]
fn owned_vulkan_session_runs_synthetic_message_with_technical_model() {
    run_technical_session(Device::Gpu);
}

#[cfg(feature = "llama-cpp")]
fn run_technical_session(device: Device) {
    let path = std::path::PathBuf::from(
        std::env::var_os("FDEC_TEST_GGUF").expect("technical GGUF fixture"),
    );
    let mut options = std::fs::OpenOptions::new();
    options.read(true);
    #[cfg(windows)]
    {
        use std::os::windows::fs::OpenOptionsExt;
        options.share_mode(1);
    }
    let admitted = AdmittedModel {
        lease: Arc::new(options.open(&path).unwrap()),
        path,
        #[cfg(windows)]
        windows_snapshot: None,
        evaluated_prompt: None,
    };
    let conf = Configuration {
        context_tokens: 2048,
        device,
        ..config()
    };
    let lim = Limits::new(1, Duration::from_secs(120), Duration::from_secs(60)).unwrap();
    let runtime = Runtime::start(admitted, conf, lim).expect("owned technical session");
    assert_eq!(runtime.effective_device(), device);
    let outcome = runtime
        .submit(msg(), settings())
        .unwrap()
        .wait()
        .expect("bounded advisory result");
    assert!(serde_json::to_string(&outcome.classification).is_ok());
}
