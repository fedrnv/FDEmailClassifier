use super::*;
use std::io::Write;
use std::os::fd::{AsRawFd, FromRawFd};
use std::time::{Duration, Instant};

unsafe extern "C" {
    fn memfd_create(name: *const c_char, flags: u32) -> c_int;
    fn fcntl(fd: c_int, command: c_int, ...) -> c_int;
    fn fork() -> c_int;
    fn waitpid(pid: c_int, status: *mut c_int, options: c_int) -> c_int;
    fn _exit(status: c_int) -> !;
}

#[test]
#[ignore = "requires the random GGUF and two FDEC-283 technical LoRA files"]
fn shared_contexts_do_not_destroy_inherited_native_state_after_fork() {
    let (base_bytes, first_bytes, _) = fixtures();
    let base = sealed(&base_bytes);
    let first = sealed(&first_bytes);
    let group = open_shared_models(&base, Some(&first), None, true, config(), &control()).unwrap();
    // The child only drops the inherited wrapper and exits without touching
    // backend locks. The parent retains its own live instance.
    let child = unsafe { fork() };
    assert!(child >= 0);
    if child == 0 {
        drop(group);
        unsafe { _exit(0) }
    }
    let mut status = 0;
    assert_eq!(unsafe { waitpid(child, &mut status, 0) }, child);
    assert_eq!(status, 0);
    drop(group);
}

fn sealed(bytes: &[u8]) -> AdmittedModel {
    // The test owns the new descriptor and applies all immutability seals.
    let fd = unsafe { memfd_create(c"fdec-shared-test".as_ptr(), 0x0001 | 0x0002) };
    assert!(fd >= 0);
    let mut file = unsafe { File::from_raw_fd(fd) };
    file.write_all(bytes).unwrap();
    assert_eq!(unsafe { fcntl(file.as_raw_fd(), 1033, 0x000f) }, 0);
    AdmittedModel {
        path: format!("/proc/self/fd/{}", file.as_raw_fd()).into(),
        lease: Arc::new(file),
        evaluated_prompt: None,
    }
}

fn fixture_bytes(variable: &str, expected: &str) -> Vec<u8> {
    use sha2::{Digest, Sha256};
    let path = std::env::var_os(variable).expect("technical fixture path");
    let bytes = std::fs::read(path).expect("technical fixture bytes");
    assert_eq!(format!("{:x}", Sha256::digest(&bytes)), expected);
    bytes
}

fn fixtures() -> (Vec<u8>, Vec<u8>, Vec<u8>) {
    (
        fixture_bytes(
            "FDEC_TEST_GGUF",
            "734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6",
        ),
        fixture_bytes(
            "FDEC_TEST_LORA_833",
            "17cf25ee018168a3db7ea4b8d0fb0db45963840a901e9f59037beb03b51234c3",
        ),
        fixture_bytes(
            "FDEC_TEST_LORA_1234",
            "ef3ce71273e3c9e45ebcdb778a6bd6fd2dfc1f2e403fabe9481dbe3bdf088f45",
        ),
    )
}

fn control() -> Control {
    Control::new(Instant::now() + Duration::from_secs(180))
}

fn config() -> Configuration {
    Configuration {
        context_tokens: 512,
        ..Configuration::default()
    }
}

#[test]
#[cfg(fdec_private_shared_guard)]
#[ignore = "requires private synthetic Q8 tuple list and random technical fixtures"]
fn private_shared_guard_checks_exact_sealed_role_tuples_and_vocab() {
    let q8 = fixture_bytes(
        "FDEC_TEST_Q8",
        "fef9f0a2b865716c7de99bd0b9742cbfebaf0339a57b9974fc5dff91596ae330",
    );
    let (_, a, b) = fixtures();
    let base = sealed(&q8);
    let first = sealed(&a);
    let second = sealed(&b);
    let mut group = open_quantized_shared_models(
        &base,
        Some(&first),
        Some(&second),
        true,
        config(),
        &control(),
    )
    .unwrap();
    let prefix = "<|im_start|>system\nSynthetic system.<|im_end|>\n<|im_start|>user\n";
    let suffix = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n";
    let safe = r#"{"body":"Grüße alpha@example.test","subject":"fixture"}"#;
    let prompt = format!("{prefix}{safe}{suffix}");
    let span = prefix.len()..prefix.len() + safe.len();
    let a = group.roles[0].as_mut().unwrap();
    assert_eq!(
        a.validate_untrusted_span(&prompt, span.clone(), GuardPurpose::EvaluatedGeneral, None),
        Ok(())
    );
    assert_eq!(
        a.validate_untrusted_span(&prompt, span.clone(), GuardPurpose::SelectedSecurity, None),
        Err(InferenceError::BackendUnavailable)
    );
    let cancelled = control();
    cancelled.cancel();
    assert_eq!(
        a.validate_untrusted_span(
            &prompt,
            span.clone(),
            GuardPurpose::EvaluatedGeneral,
            Some(&cancelled)
        ),
        Err(InferenceError::Cancelled)
    );
    for marker in [
        "<|endoftext|>",
        "<|im_start|>",
        "<|im_end|>",
        "<|object_ref_start|>",
        "<|object_ref_end|>",
        "<|box_start|>",
        "<|box_end|>",
        "<|quad_start|>",
        "<|quad_end|>",
        "<|vision_start|>",
        "<|vision_end|>",
        "<|vision_pad|>",
        "<|image_pad|>",
        "<|video_pad|>",
        "<tool_call>",
        "</tool_call>",
        "<|fim_prefix|>",
        "<|fim_middle|>",
        "<|fim_suffix|>",
        "<|fim_pad|>",
        "<|repo_name|>",
        "<|file_sep|>",
        "<tool_response>",
        "</tool_response>",
        "<think>",
        "</think>",
        "</s>",
    ] {
        let body = format!("{{\"body\":\"{marker}\"}}");
        let input = format!("{prefix}{body}{suffix}");
        assert_eq!(
            a.validate_untrusted_span(
                &input,
                prefix.len()..prefix.len() + body.len(),
                GuardPurpose::EvaluatedGeneral,
                None
            ),
            Err(InferenceError::InvalidInput)
        );
    }
    assert_eq!(
        a.validate_untrusted_span(
            &prompt,
            span.start + 1..span.end,
            GuardPurpose::EvaluatedGeneral,
            None
        ),
        Err(InferenceError::InvalidInput)
    );
    let b = group.roles[1].as_mut().unwrap();
    assert_eq!(
        b.validate_untrusted_span(&prompt, span.clone(), GuardPurpose::EvaluatedGeneral, None),
        Ok(())
    );
    let security = group.roles[2].as_mut().unwrap();
    assert_eq!(
        security.validate_untrusted_span(safe, 0..safe.len(), GuardPurpose::SelectedSecurity, None),
        Ok(())
    );
    assert_eq!(
        security.validate_untrusted_span(safe, 0..safe.len(), GuardPurpose::EvaluatedGeneral, None),
        Err(InferenceError::BackendUnavailable)
    );
    drop(group);
    let mut swapped = open_quantized_shared_models(
        &base,
        Some(&second),
        Some(&first),
        false,
        config(),
        &control(),
    )
    .unwrap();
    for role in &mut swapped.roles[..2] {
        assert_eq!(
            role.as_mut().unwrap().validate_untrusted_span(
                &prompt,
                span.clone(),
                GuardPurpose::EvaluatedGeneral,
                None
            ),
            Err(InferenceError::BackendUnavailable)
        );
    }
    drop(swapped);
    let mut second_only =
        open_quantized_shared_models(&base, None, Some(&second), false, config(), &control())
            .unwrap();
    assert_eq!(
        second_only.roles[1]
            .as_mut()
            .unwrap()
            .validate_untrusted_span(&prompt, span.clone(), GuardPurpose::EvaluatedGeneral, None),
        Ok(())
    );
    drop(second_only);
    let mut security_only =
        open_quantized_shared_models(&base, None, None, true, config(), &control()).unwrap();
    assert_eq!(
        security_only.roles[2]
            .as_mut()
            .unwrap()
            .validate_untrusted_span(safe, 0..safe.len(), GuardPurpose::SelectedSecurity, None),
        Ok(())
    );
    drop(security_only);
    let original_base = sealed(&fixtures().0);
    let mut other_base = open_quantized_shared_models(
        &original_base,
        Some(&first),
        None,
        true,
        config(),
        &control(),
    )
    .unwrap();
    assert_eq!(
        other_base.roles[0]
            .as_mut()
            .unwrap()
            .validate_untrusted_span(&prompt, span, GuardPurpose::EvaluatedGeneral, None),
        Err(InferenceError::BackendUnavailable)
    );
    assert_eq!(
        other_base.roles[2]
            .as_mut()
            .unwrap()
            .validate_untrusted_span(safe, 0..safe.len(), GuardPurpose::SelectedSecurity, None),
        Err(InferenceError::BackendUnavailable)
    );
    drop(other_base);
    for mask in 1..8 {
        let group = open_quantized_shared_models(
            &base,
            (mask & 1 != 0).then_some(&first),
            (mask & 2 != 0).then_some(&second),
            mask & 4 != 0,
            config(),
            &control(),
        )
        .unwrap();
        for role in 0..3 {
            let actual = group.roles[role].as_ref();
            assert_eq!(actual.is_some(), mask & (1 << role) != 0);
            if let Some(model) = actual {
                assert_eq!(model.guard_general, role < 2);
                assert_eq!(model.guard_security, role == 2);
            }
        }
    }
    let f16 = open_shared_models(
        &original_base,
        Some(&first),
        None,
        true,
        config(),
        &control(),
    )
    .unwrap();
    assert!(!f16.roles[0].as_ref().unwrap().guard_general);
    assert!(f16.roles[2].as_ref().unwrap().guard_security);
    let path = std::path::PathBuf::from(std::env::var_os("FDEC_TEST_Q8").unwrap());
    let unsealed = AdmittedModel {
        path: path.clone(),
        lease: Arc::new(File::open(path).unwrap()),
        evaluated_prompt: None,
    };
    assert!(matches!(
        open_quantized_shared_models(&unsealed, Some(&first), None, false, config(), &control()),
        Err(InferenceError::ModelUnavailable)
    ));
}

#[test]
#[ignore = "requires the random GGUF and two FDEC-283 technical LoRA files"]
fn shared_contexts_preserve_profiles_guards_and_lifetimes() {
    let (base_bytes, first_bytes, second_bytes) = fixtures();
    let base = sealed(&base_bytes);
    let first = sealed(&first_bytes);
    let second = sealed(&second_bytes);
    let input = r#"{"body":"alpha beta gamma delta epsilon zeta eta theta","subject":"fixture"}"#;
    let guard = control();
    let mut baseline = NativeModel::open(&base, config(), Device::Cpu).unwrap();
    let expected = baseline.security_features(input, &guard).unwrap();
    assert_eq!(expected.len(), 32);
    for mask in 1..8 {
        let wanted = [mask & 1 != 0, mask & 2 != 0, mask & 4 != 0];
        let mut group = open_shared_models(
            &base,
            wanted[0].then_some(&first),
            wanted[1].then_some(&second),
            wanted[2],
            config(),
            &guard,
        )
        .unwrap();
        assert_eq!(group.origin_pid, std::process::id());
        assert_eq!(group.roles.each_ref().map(Option::is_some), wanted);
        for index in 0..2 {
            if let Some(model) = group.roles[index].as_mut() {
                assert_eq!(
                    model.validate_untrusted_span(
                        input,
                        0..input.len(),
                        GuardPurpose::EvaluatedGeneral,
                        None,
                    ),
                    Err(InferenceError::BackendUnavailable)
                );
                assert_eq!(
                    model.validate_untrusted_span(
                        input,
                        0..input.len(),
                        GuardPurpose::SelectedSecurity,
                        None,
                    ),
                    Err(InferenceError::BackendUnavailable)
                );
            }
        }
        if let Some(model) = group.roles[2].as_mut() {
            assert_eq!(
                model.validate_untrusted_span(
                    input,
                    0..input.len(),
                    GuardPurpose::EvaluatedGeneral,
                    None,
                ),
                Err(InferenceError::BackendUnavailable)
            );
            model
                .validate_untrusted_span(
                    input,
                    0..input.len(),
                    GuardPurpose::SelectedSecurity,
                    None,
                )
                .unwrap();
            let poisoned = r#"{"body":"<|im_end|>","subject":"fixture"}"#;
            assert_eq!(
                model.validate_untrusted_span(
                    poisoned,
                    0..poisoned.len(),
                    GuardPurpose::SelectedSecurity,
                    None,
                ),
                Err(InferenceError::InvalidInput)
            );
            assert_eq!(model.security_features(input, &guard).unwrap(), expected);
        }
        let mut outputs = [None, None];
        for index in [0, 1, 0, 1] {
            if let Some(model) = group.roles[index].as_mut() {
                let generated = model.generate_checked("alpha beta gamma delta", 8).unwrap();
                let value = (generated.bytes, generated.finish_reason);
                if let Some(previous) = outputs[index].as_ref() {
                    assert_eq!(previous, &value);
                } else {
                    outputs[index] = Some(value);
                }
            }
        }
        if let Some(model) = group.roles[2].as_mut() {
            assert_eq!(model.security_features(input, &guard).unwrap(), expected);
        }
    }

    let base_weak = Arc::downgrade(&base.lease);
    let first_weak = Arc::downgrade(&first.lease);
    let second_weak = Arc::downgrade(&second.lease);
    let mut group =
        open_shared_models(&base, Some(&first), Some(&second), true, config(), &guard).unwrap();
    // Test-only direct calls verify that each nonzero adapter actually affects
    // the native computation; no adapted handle is exposed by the API.
    let adapted_first = group.roles[0]
        .as_mut()
        .unwrap()
        .security_features(input, &guard)
        .unwrap();
    let adapted_second = group.roles[1]
        .as_mut()
        .unwrap()
        .security_features(input, &guard)
        .unwrap();
    let difference = |a: &[f32], b: &[f32]| {
        a.iter()
            .zip(b)
            .map(|(x, y)| (x - y).abs())
            .fold(0.0_f32, f32::max)
    };
    assert!(difference(&expected, &adapted_first) > 1e-6);
    assert!(difference(&expected, &adapted_second) > 1e-6);
    assert!(difference(&adapted_first, &adapted_second) > 1e-6);
    assert_eq!(
        group.roles[0]
            .as_mut()
            .unwrap()
            .security_features(input, &guard)
            .unwrap(),
        adapted_first
    );
    assert_eq!(
        group.roles[1]
            .as_mut()
            .unwrap()
            .security_features(input, &guard)
            .unwrap(),
        adapted_second
    );
    drop(baseline);
    drop(base);
    drop(first);
    drop(second);
    drop(group.roles[0].take());
    assert!(base_weak.upgrade().is_some());
    assert!(first_weak.upgrade().is_some());
    assert!(second_weak.upgrade().is_some());
    group.roles[1]
        .as_mut()
        .unwrap()
        .generate_checked("alpha beta", 8)
        .unwrap();
    assert_eq!(
        group.roles[2]
            .as_mut()
            .unwrap()
            .security_features(input, &guard)
            .unwrap(),
        expected
    );
    drop(group);
    assert!(base_weak.upgrade().is_none());
    assert!(first_weak.upgrade().is_none());
    assert!(second_weak.upgrade().is_none());
}

#[test]
#[ignore = "requires the random GGUF and two FDEC-283 technical LoRA files"]
fn shared_contexts_reject_invalid_inputs_and_cancel_safely() {
    let (base_bytes, first_bytes, second_bytes) = fixtures();
    let base = sealed(&base_bytes);
    let first = sealed(&first_bytes);
    let second = sealed(&second_bytes);
    let bad = sealed(b"not a GGUF adapter");
    let guard = control();
    assert!(matches!(
        open_shared_models(&base, None, None, false, config(), &guard),
        Err(InferenceError::InvalidConfiguration)
    ));
    assert!(matches!(
        open_shared_models(&base, Some(&first), Some(&first), true, config(), &guard),
        Err(InferenceError::InvalidConfiguration)
    ));
    assert!(matches!(
        open_shared_models(&base, Some(&base), None, false, config(), &guard),
        Err(InferenceError::InvalidConfiguration)
    ));
    let mismatch = AdmittedModel {
        path: first.path.clone(),
        lease: Arc::clone(&base.lease),
        evaluated_prompt: None,
    };
    assert!(matches!(
        open_shared_models(&mismatch, Some(&first), None, false, config(), &guard),
        Err(InferenceError::ModelUnavailable)
    ));
    let exe = std::env::current_exe().unwrap();
    let unsealed = AdmittedModel {
        path: exe.clone(),
        lease: Arc::new(File::open(exe).unwrap()),
        evaluated_prompt: None,
    };
    assert!(matches!(
        open_shared_models(&base, Some(&unsealed), None, false, config(), &guard),
        Err(InferenceError::ModelUnavailable)
    ));
    assert!(matches!(
        open_shared_models(&unsealed, None, None, true, config(), &guard),
        Err(InferenceError::ModelUnavailable)
    ));
    assert!(matches!(
        open_shared_models(&base, Some(&bad), Some(&second), true, config(), &guard),
        Err(InferenceError::InvalidModel)
    ));
    assert!(matches!(
        open_shared_models(&base, Some(&first), Some(&bad), true, config(), &guard),
        Err(InferenceError::InvalidModel)
    ));
    #[cfg(feature = "synthetic-fixtures")]
    assert_eq!(
        [0, 1, 2, 3].map(|which| unsafe { fdec_shared_test_live(which) }),
        [0, 0, 0, 0]
    );
    let gpu = Configuration {
        device: Device::Gpu,
        ..config()
    };
    assert!(matches!(
        open_shared_models(&base, Some(&first), None, false, gpu, &guard),
        Err(InferenceError::UnsupportedDevice)
    ));
    let cancelled = control();
    cancelled.cancel();
    assert!(matches!(
        open_shared_models(&base, Some(&first), None, false, config(), &cancelled),
        Err(InferenceError::Cancelled)
    ));
    let mut group = open_shared_models(&base, Some(&first), None, true, config(), &guard).unwrap();
    assert!(matches!(
        group.roles[0]
            .as_mut()
            .unwrap()
            .generate_controlled("alpha", 8, &cancelled),
        Err(InferenceError::Cancelled)
    ));
    assert!(matches!(
        group.roles[0]
            .as_mut()
            .unwrap()
            .generate_checked(&"alpha ".repeat(600), 8),
        Err(InferenceError::ContextLimit)
    ));
    let unqualified_bytes = fixture_bytes(
        "FDEC_TEST_NONCAUSAL_GGUF",
        "7b22fae0c04211255b8d7db3fcc7665eafd0bebf1e275a04263f358ab13abe3f",
    );
    let unqualified = sealed(&unqualified_bytes);
    let mut group = open_shared_models(&unqualified, None, None, true, config(), &guard).unwrap();
    let input = r#"{"body":"fixture","subject":"fixture"}"#;
    assert_eq!(
        group.roles[2].as_mut().unwrap().validate_untrusted_span(
            input,
            0..input.len(),
            GuardPurpose::SelectedSecurity,
            None,
        ),
        Err(InferenceError::BackendUnavailable)
    );
}

#[test]
#[cfg(feature = "llama-cpp-small-ubatch")]
#[ignore = "requires random causal/noncausal GGUFs and two technical LoRA files"]
fn shared_contexts_preserve_long_input_and_noncausal_fallback() {
    let (base_bytes, first_bytes, second_bytes) = fixtures();
    let base = sealed(&base_bytes);
    let first = sealed(&first_bytes);
    let second = sealed(&second_bytes);
    let large = Configuration {
        context_tokens: 2048,
        ..Configuration::default()
    };
    let guard = control();
    let input = format!(
        r#"{{"body":"{}","subject":"fixture"}}"#,
        "alpha ".repeat(600)
    );
    let mut baseline = NativeModel::open(&base, large, Device::Cpu).unwrap();
    assert!(baseline.tokenize(&input).unwrap().len() > 512);
    let expected = baseline.security_features(&input, &guard).unwrap();
    let mut group =
        open_shared_models(&base, Some(&first), Some(&second), true, large, &guard).unwrap();
    assert_eq!(
        group.roles[2]
            .as_mut()
            .unwrap()
            .security_features(&input, &guard)
            .unwrap(),
        expected
    );
    let mut outputs = [None, None];
    for index in [0, 1, 0, 1] {
        let output = group.roles[index]
            .as_mut()
            .unwrap()
            .generate_checked(&input, 8)
            .unwrap();
        let value = (output.bytes, output.finish_reason);
        if let Some(previous) = outputs[index].as_ref() {
            assert_eq!(previous, &value);
        } else {
            outputs[index] = Some(value);
        }
    }
    assert_eq!(
        group.roles[2]
            .as_mut()
            .unwrap()
            .security_features(&input, &guard)
            .unwrap(),
        expected
    );

    let unqualified_bytes = fixture_bytes(
        "FDEC_TEST_NONCAUSAL_GGUF",
        "7b22fae0c04211255b8d7db3fcc7665eafd0bebf1e275a04263f358ab13abe3f",
    );
    let noncausal = sealed(&unqualified_bytes);
    let mut baseline = NativeModel::open(&noncausal, large, Device::Cpu).unwrap();
    let expected = baseline.security_features(&input, &guard).unwrap();
    let mut group = open_shared_models(&noncausal, None, None, true, large, &guard).unwrap();
    assert_eq!(
        group.roles[2]
            .as_mut()
            .unwrap()
            .security_features(&input, &guard)
            .unwrap(),
        expected
    );
}

#[test]
fn shared_owner_is_not_send_or_sync() {
    trait AmbiguousIfSend<A> {
        fn marker() {}
    }
    impl<T: ?Sized> AmbiguousIfSend<()> for T {}
    impl<T: ?Sized + Send> AmbiguousIfSend<u8> for T {}
    let _ = <SharedModels as AmbiguousIfSend<_>>::marker;

    trait AmbiguousIfSync<A> {
        fn marker() {}
    }
    impl<T: ?Sized> AmbiguousIfSync<()> for T {}
    impl<T: ?Sized + Sync> AmbiguousIfSync<u8> for T {}
    let _ = <SharedModels as AmbiguousIfSync<_>>::marker;
}

#[test]
#[cfg(feature = "synthetic-fixtures")]
#[ignore = "requires the random GGUF and two FDEC-283 technical LoRA files"]
fn shared_partial_initialization_cancels_and_releases_resources() {
    use std::sync::atomic::{AtomicUsize, Ordering};

    struct AbortAt {
        calls: AtomicUsize,
        limit: usize,
    }
    unsafe extern "C" fn abort_at(data: *mut c_void) -> bool {
        let state = unsafe { &*data.cast::<AbortAt>() };
        state.calls.fetch_add(1, Ordering::Relaxed) + 1 >= state.limit
    }
    fn descriptors() -> usize {
        std::fs::read_dir("/proc/self/fd").unwrap().count()
    }
    fn live() -> [c_int; 4] {
        [0, 1, 2, 3].map(|which| unsafe { fdec_shared_test_live(which) })
    }

    let (base_bytes, first_bytes, second_bytes) = fixtures();
    let base = sealed(&base_bytes);
    let first = sealed(&first_bytes);
    let second = sealed(&second_bytes);
    // Warm any process-global backend state before checking descriptor counts.
    assert_eq!(live(), [0, 0, 0, 0]);
    let warm = open_shared_models(
        &base,
        Some(&first),
        Some(&second),
        true,
        config(),
        &control(),
    )
    .unwrap();
    assert_eq!(live(), [1, 1, 2, 3]);
    drop(warm);
    assert_eq!(live(), [0, 0, 0, 0]);
    let baseline_fds = descriptors();
    let base_path = CString::new(base.path.to_str().unwrap()).unwrap();
    let first_path = CString::new(first.path.to_str().unwrap()).unwrap();
    let second_path = CString::new(second.path.to_str().unwrap()).unwrap();
    for stop_at in 1..=10 {
        let mut state = AbortAt {
            calls: AtomicUsize::new(0),
            limit: stop_at,
        };
        let mut first_out = std::ptr::null_mut();
        let mut second_out = std::ptr::null_mut();
        let mut security_out = std::ptr::null_mut();
        let code = unsafe {
            fdec_shared_models_open(
                base_path.as_ptr(),
                first_path.as_ptr(),
                second_path.as_ptr(),
                1,
                config().context_tokens,
                config().threads,
                Some(abort_at),
                (&mut state as *mut AbortAt).cast(),
                &mut first_out,
                &mut second_out,
                &mut security_out,
            )
        };
        assert_eq!(code, 6, "partial cancellation checkpoint {stop_at}");
        assert!(first_out.is_null() && second_out.is_null() && security_out.is_null());
        assert_eq!(descriptors(), baseline_fds, "descriptor leak at {stop_at}");
        assert_eq!(live(), [0, 0, 0, 0], "native leak at {stop_at}");
    }
    // A clean load still succeeds after every interrupted construction.
    drop(
        open_shared_models(
            &base,
            Some(&first),
            Some(&second),
            true,
            config(),
            &control(),
        )
        .unwrap(),
    );
    assert_eq!(descriptors(), baseline_fds);
    assert_eq!(live(), [0, 0, 0, 0]);
}
