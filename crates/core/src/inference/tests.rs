use super::*;
use std::path::Path;

fn fixture(path: &Path) -> AdmittedModel {
    let lease_path = if path.is_file() {
        path.to_owned()
    } else {
        std::env::current_exe().unwrap()
    };
    let mut options = std::fs::OpenOptions::new();
    options.read(true);
    #[cfg(windows)]
    {
        use std::os::windows::fs::OpenOptionsExt;
        options.share_mode(1); // FILE_SHARE_READ: exclude writes and replacement.
    }
    AdmittedModel {
        path: path.into(),
        lease: Arc::new(options.open(lease_path).unwrap()),
        #[cfg(windows)]
        windows_snapshot: None,
        evaluated_prompt: None,
    }
}

#[cfg(all(feature = "llama-cpp", target_os = "linux", fdec_private_guard))]
#[test]
#[ignore = "requires a private qualified GGUF on the authorized host"]
fn private_qualified_file_without_seals_cannot_use_the_guard() {
    let path = PathBuf::from(std::env::var_os("FDEC_PRIVATE_TEST_GGUF").unwrap());
    let mut model = load(&fixture(&path), Configuration::default()).unwrap();
    let input = r#"{"body":"synthetic","subject":"synthetic"}"#;
    assert_eq!(
        model.validate_untrusted_span(input, 0..input.len(), GuardPurpose::SelectedSecurity, None,),
        Err(InferenceError::BackendUnavailable)
    );
    assert_eq!(
        model.validate_untrusted_span(input, 0..input.len(), GuardPurpose::EvaluatedGeneral, None,),
        Err(InferenceError::BackendUnavailable)
    );
}

#[cfg(all(feature = "llama-cpp", target_os = "linux", fdec_private_guard))]
#[test]
#[ignore = "requires the six private qualified GGUFs on the authorized host"]
fn private_quantized_guards_reject_markers_and_wrong_purpose() {
    use crate::models::{ModelDigest, Registry};
    use sha2::{Digest, Sha256};
    use std::fs;
    use std::io::Read;
    use std::os::unix::fs::DirBuilderExt;
    use std::time::{SystemTime, UNIX_EPOCH};

    struct PrivateTestDir(PathBuf);
    impl Drop for PrivateTestDir {
        fn drop(&mut self) {
            let _ = fs::remove_dir_all(&self.0);
        }
    }

    let source = PathBuf::from(std::env::var_os("FDEC_PRIVATE_TEST_DIR").unwrap());
    let cases = [
        ("provider_833-Q8_0.gguf", GuardPurpose::EvaluatedGeneral),
        ("provider_833-Q4_K_M.gguf", GuardPurpose::EvaluatedGeneral),
        ("provider_1234-Q8_0.gguf", GuardPurpose::EvaluatedGeneral),
        ("provider_1234-Q4_K_M.gguf", GuardPurpose::EvaluatedGeneral),
        ("base_encoder-Q8_0.gguf", GuardPurpose::SelectedSecurity),
        ("base_encoder-Q4_K_M.gguf", GuardPurpose::SelectedSecurity),
    ];
    const PREFIX: &str = "<|im_start|>system\nSynthetic system.<|im_end|>\n<|im_start|>user\n";
    const SUFFIX: &str = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n";
    for (index, (name, purpose)) in cases.into_iter().enumerate() {
        let original = source.join(name);
        let mut file = fs::File::open(&original).unwrap();
        let mut sha = Sha256::new();
        let mut bytes = [0u8; 65536];
        loop {
            let count = file.read(&mut bytes).unwrap();
            if count == 0 {
                break;
            }
            sha.update(&bytes[..count]);
        }
        let digest = format!("{:x}", sha.finalize());
        let size = usize::try_from(file.metadata().unwrap().len()).unwrap();
        let root = std::env::temp_dir().join(format!(
            "fdec-private-guard-{}-{}-{index}",
            std::process::id(),
            SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        fs::DirBuilder::new().mode(0o700).create(&root).unwrap();
        let cleanup = PrivateTestDir(root.clone());
        let path = root.join(format!("{digest}.gguf"));
        if fs::hard_link(&original, &path).is_err() {
            fs::copy(&original, &path).unwrap();
        }
        let registry = Registry::with_budget(&root, size + 1024, size * 3).unwrap();
        registry
            .activate(
                registry
                    .prepare(ModelDigest::parse(&digest).unwrap())
                    .unwrap(),
                0,
                |_| true,
            )
            .unwrap();
        let view = registry.view().unwrap();
        let snapshot = view.snapshot().unwrap();
        let sealed = snapshot.seal_for_native().unwrap();
        let admitted = AdmittedModel {
            path: sealed.path().into(),
            lease: sealed._lease.clone(),
            evaluated_prompt: None,
        };
        let mut model = load(
            &admitted,
            Configuration {
                context_tokens: 2048,
                ..Configuration::default()
            },
        )
        .unwrap();
        let check = |model: &mut dyn Model, body: &str| {
            let json = format!(r#"{{"body":"{body}","subject":"synthetic"}}"#);
            let (input, span) = if purpose == GuardPurpose::EvaluatedGeneral {
                (
                    format!("{PREFIX}{json}{SUFFIX}"),
                    PREFIX.len()..PREFIX.len() + json.len(),
                )
            } else {
                let len = json.len();
                (json, 0..len)
            };
            model.validate_untrusted_span(&input, span, purpose, None)
        };
        assert_eq!(check(&mut *model, "synthetic"), Ok(()));
        for marker in ["<|im_start|>", "</s>", "<think>"] {
            assert_eq!(
                check(&mut *model, marker),
                Err(InferenceError::InvalidInput)
            );
        }
        let other = if purpose == GuardPurpose::EvaluatedGeneral {
            GuardPurpose::SelectedSecurity
        } else {
            GuardPurpose::EvaluatedGeneral
        };
        let plain = r#"{"body":"synthetic","subject":"synthetic"}"#;
        assert_eq!(
            model.validate_untrusted_span(plain, 0..plain.len(), other, None),
            Err(InferenceError::BackendUnavailable)
        );
        drop(model);
        drop(admitted);
        drop(sealed);
        drop(view);
        drop(registry);
        fs::remove_dir_all(&root).unwrap();
        drop(cleanup);
    }
}

#[cfg(all(feature = "llama-cpp", any(target_os = "linux", windows)))]
#[test]
#[ignore = "requires FDEC_TEST_GGUF pointing to a locally generated random-weight technical model"]
fn selected_token_guard_checks_native_vocabulary_and_template_boundaries() {
    use crate::models::{ModelDigest, Registry};
    use std::fs;
    use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

    const HASH: &str = "734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6";
    let original = std::path::PathBuf::from(std::env::var_os("FDEC_TEST_GGUF").unwrap());
    let mut unprotected = load(&fixture(&original), Configuration::default()).unwrap();
    let plain = r#"{"body":"safe","subject":"safe"}"#;
    assert_eq!(
        unprotected.validate_untrusted_span(
            plain,
            0..plain.len(),
            GuardPurpose::SelectedSecurity,
            None
        ),
        Err(InferenceError::BackendUnavailable)
    );
    drop(unprotected);

    let root = std::env::temp_dir().join(format!(
        "fdec-guard-{}-{}",
        std::process::id(),
        SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos()
    ));
    fs::create_dir(&root).unwrap();
    let path = root.join(format!("{HASH}.gguf"));
    fs::copy(&original, &path).unwrap();
    let size = usize::try_from(fs::metadata(&path).unwrap().len()).unwrap();
    let registry = Registry::with_budget(&root, size + 1024, size * 3).unwrap();
    registry
        .activate(
            registry.prepare(ModelDigest::parse(HASH).unwrap()).unwrap(),
            0,
            |_| true,
        )
        .unwrap();
    let view = registry.view().unwrap();
    let snapshot = view.snapshot().unwrap();
    #[cfg(target_os = "linux")]
    let admitted = {
        let sealed = snapshot.seal_for_native().unwrap();
        AdmittedModel {
            path: sealed.path().into(),
            lease: sealed._lease.clone(),
            evaluated_prompt: None,
        }
    };
    #[cfg(windows)]
    let admitted = {
        let staged = Arc::new(snapshot.windows_for_native(&root).unwrap());
        AdmittedModel {
            path: std::path::PathBuf::new(),
            lease: Arc::new(staged._lease._file.try_clone().unwrap()),
            windows_snapshot: Some(staged),
            evaluated_prompt: None,
        }
    };
    let mut model = load(
        &admitted,
        Configuration {
            context_tokens: 2048,
            ..Configuration::default()
        },
    )
    .unwrap();
    drop(admitted);

    const PREFIX: &str = "<|im_start|>system\nSynthetic system.<|im_end|>\n<|im_start|>user\n";
    const SUFFIX: &str = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n";
    let input = r#"{"body":"Привет < 3 and \"quoted\" \\ path","subject":"Name <a@example.org>"}"#;
    let parsed: serde_json::Value = serde_json::from_str(input).unwrap();
    assert_eq!(parsed["body"], "Привет < 3 and \"quoted\" \\ path");
    let full = format!("{PREFIX}{input}{SUFFIX}");
    let span = PREFIX.len()..PREFIX.len() + input.len();
    let tokens = model.tokenize(&full).unwrap();
    assert_eq!(
        model.validate_untrusted_span(&full, span.clone(), GuardPurpose::EvaluatedGeneral, None),
        Ok(())
    );
    assert_eq!(model.tokenize(&full).unwrap(), tokens);
    assert_eq!(
        model.validate_untrusted_span(input, 0..input.len(), GuardPurpose::SelectedSecurity, None),
        Ok(())
    );

    let markers = [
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
    ];
    for marker in markers {
        assert!(!marker.contains(['{', '}']));
        for field in ["body", "subject"] {
            let mut item = serde_json::json!({"body":"safe","subject":"safe"});
            item[field] = serde_json::json!(marker);
            let payload = serde_json::to_string(&item).unwrap();
            let prompt = format!("{PREFIX}{payload}{SUFFIX}");
            assert_eq!(
                model.validate_untrusted_span(
                    &prompt,
                    PREFIX.len()..PREFIX.len() + payload.len(),
                    GuardPurpose::EvaluatedGeneral,
                    None
                ),
                Err(InferenceError::InvalidInput)
            );
            assert_eq!(
                model.validate_untrusted_span(
                    &payload,
                    0..payload.len(),
                    GuardPurpose::SelectedSecurity,
                    None
                ),
                Err(InferenceError::InvalidInput)
            );
        }
    }
    let unicode = full.find('П').unwrap();
    assert_eq!(
        model.validate_untrusted_span(
            &full,
            unicode + 1..span.end,
            GuardPurpose::EvaluatedGeneral,
            None
        ),
        Err(InferenceError::InvalidInput)
    );
    assert_eq!(
        model.validate_untrusted_span(
            &full,
            span.start - 1..span.end,
            GuardPurpose::EvaluatedGeneral,
            None
        ),
        Err(InferenceError::InvalidInput)
    );
    assert_eq!(
        model.validate_untrusted_span(
            &full,
            span.start..span.end + 1,
            GuardPurpose::EvaluatedGeneral,
            None
        ),
        Err(InferenceError::InvalidInput)
    );
    let stopped = Control::new(Instant::now() + Duration::from_secs(5));
    stopped.cancel();
    assert_eq!(
        model.validate_untrusted_span(&full, span, GuardPurpose::EvaluatedGeneral, Some(&stopped)),
        Err(InferenceError::Cancelled)
    );
    drop(model);
    drop(view);
    drop(registry);
    fs::remove_file(path).unwrap();
    fs::remove_dir(root).unwrap();
}

#[cfg(feature = "llama-cpp")]
#[test]
#[ignore = "requires FDEC_TEST_GGUF pointing to a locally generated random-weight technical model"]
fn qwen_producer_prompt_tokens_match_native_cpu() {
    let path = std::path::PathBuf::from(
        std::env::var_os("FDEC_TEST_GGUF").expect("technical GGUF fixture"),
    );
    let mut model = load(&fixture(&path), Configuration::default()).expect("technical model");
    let prompt = "<|im_start|>system\nSynthetic system instruction.<|im_end|>\n<|im_start|>user\n{\"body\":\"hello\",\"subject\":\"demo\"}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n";
    // Produced independently by the pinned original Qwen tokenizer using the
    // producer's exact chat-template options on this synthetic message.
    let expected = vec![
        151644, 8948, 198, 37134, 17556, 1849, 7600, 13, 151645, 198, 151644, 872, 198, 4913, 2599,
        3252, 14990, 2198, 11501, 3252, 25762, 9207, 151645, 198, 151644, 77091, 198, 151667, 271,
        151668, 271,
    ];
    assert_eq!(model.tokenize(prompt).unwrap(), expected);
}

#[test]
fn security_features_are_unavailable_without_backend_support() {
    struct Unsupported;
    impl Model for Unsupported {
        fn effective_device(&self) -> Device {
            Device::Cpu
        }
        fn tokenize(&mut self, _: &str) -> Result<Vec<i32>, InferenceError> {
            Ok(vec![1])
        }
        fn generate(&mut self, _: &str, _: u32) -> Result<Vec<u8>, InferenceError> {
            Ok(vec![])
        }
    }
    let control = Control::new(Instant::now() + std::time::Duration::from_secs(5));
    assert!(matches!(
        Unsupported.security_features("{}", &control),
        Err(InferenceError::BackendUnavailable)
    ));
}

#[cfg(feature = "llama-cpp")]
#[test]
#[ignore = "requires FDEC_TEST_NONCAUSAL_GGUF pointing to a random-weight non-causal technical model"]
fn microbatch_noncausal_model_keeps_long_logical_batch_safe() {
    let path = std::path::PathBuf::from(
        std::env::var_os("FDEC_TEST_NONCAUSAL_GGUF").expect("non-causal technical GGUF fixture"),
    );
    let config = Configuration {
        context_tokens: 2048,
        ..Configuration::default()
    };
    let mut model = load(&fixture(&path), config).expect("non-causal technical model");
    let input = "alpha ".repeat(600);
    let count = model.tokenize(&input).expect("tokenize").len();
    assert!(count > 512 && count + 8 < 2048);
    let first = model
        .generate_checked(&input, 8)
        .expect("long non-causal generation");
    let second = model
        .generate_checked(&input, 8)
        .expect("repeated generation");
    assert_eq!(first.bytes, second.bytes);
    assert_eq!(first.finish_reason, second.finish_reason);
}

#[cfg(feature = "llama-cpp")]
#[test]
#[ignore = "requires FDEC_TEST_GGUF pointing to the random-weight technical Qwen model"]
fn microbatch_boundaries_preserve_technical_features_and_generation() {
    use sha2::{Digest, Sha256};
    let path = std::path::PathBuf::from(
        std::env::var_os("FDEC_TEST_GGUF").expect("technical GGUF fixture"),
    );
    let bytes = std::fs::read(&path).expect("technical model bytes");
    assert_eq!(
        format!("{:x}", Sha256::digest(&bytes)),
        "734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6"
    );
    drop(bytes);
    let reference: serde_json::Value =
        serde_json::from_str(include_str!("fixtures/microbatch-technical-reference.json")).unwrap();
    assert_eq!(
        reference["model_sha256"],
        "734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6"
    );
    let config = Configuration {
        context_tokens: 2048,
        ..Configuration::default()
    };
    let mut model = load(&fixture(&path), config).expect("technical model");
    let control = Control::new(Instant::now() + std::time::Duration::from_secs(180));
    for wanted in [512, 513, 600, 700] {
        let input = (450..=750)
            .find_map(|count| {
                let input = "alpha ".repeat(count);
                (model.tokenize(&input).ok()?.len() == wanted).then_some(input)
            })
            .expect("technical boundary input");
        let vector = model
            .security_features(&input, &control)
            .expect("security features");
        assert_eq!(vector.len(), 32);
        assert!(vector.iter().all(|value| value.is_finite()));
        assert_eq!(vector, model.security_features(&input, &control).unwrap());
        let expected = reference["values"][wanted.to_string()]["features"]
            .as_array()
            .unwrap();
        assert_eq!(expected.len(), vector.len());
        for (actual, expected) in vector.iter().zip(expected) {
            assert!(
                (f64::from(*actual) - expected.as_f64().unwrap()).abs() < 0.002,
                "technical feature drift"
            );
        }
        let first = model.generate_checked(&input, 8).expect("generation");
        let second = model
            .generate_checked(&input, 8)
            .expect("repeated generation");
        assert_eq!(first.bytes, second.bytes);
        assert_eq!(first.finish_reason, second.finish_reason);
        assert_eq!(
            format!("{:x}", Sha256::digest(&first.bytes)),
            reference["values"][wanted.to_string()]["generation_sha256"]
                .as_str()
                .unwrap()
        );
    }
    let too_long = "alpha ".repeat(2050);
    assert!(matches!(
        model.security_features(&too_long, &control),
        Err(InferenceError::ContextLimit)
    ));
    control.cancel();
    assert!(matches!(
        model.security_features("synthetic", &control),
        Err(InferenceError::Cancelled)
    ));
}

#[cfg(feature = "llama-cpp")]
#[test]
#[ignore = "requires FDEC_TEST_GGUF pointing to the random-weight technical Qwen model"]
fn security_features_match_independent_cpu_reference() {
    let path = std::path::PathBuf::from(
        std::env::var_os("FDEC_TEST_GGUF").expect("technical GGUF fixture"),
    );
    let mut model = load(&fixture(&path), Configuration::default()).expect("technical model");
    let control = Control::new(Instant::now() + std::time::Duration::from_secs(60));
    // Independent PyTorch Qwen3 final-hidden-state calculation on the random
    // fixture; the native technical GGUF stores the same fixture in f16.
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
    let input = r#"{"body":"example","subject":"synthetic"}"#;
    let actual = model
        .security_features(input, &control)
        .expect("synthetic features");
    assert_eq!(actual.len(), expected.len());
    for (a, b) in actual.iter().zip(expected) {
        assert!(
            (a - b).abs() < 0.02,
            "technical feature differs from CPU reference"
        );
    }
    // This input is 159 tokens in the original tokenizer and verifies that
    // only the final 128 token states contribute to the mean.
    let long_input = format!(
        r#"{{"body":"{}","subject":"synthetic"}}"#,
        "alpha ".repeat(150)
    );
    let expected_long = [
        -0.17191483,
        -0.2952466,
        -0.9032938,
        1.1539736,
        1.5116047,
        -0.7315195,
        -0.9261474,
        -0.23736271,
        0.4683875,
        0.25071034,
        0.095358,
        2.91296,
        0.1047209,
        -0.47431877,
        0.8445475,
        0.64635587,
        -0.6853572,
        0.6554953,
        -0.8353001,
        -0.1453754,
        -0.031026052,
        -1.1778277,
        2.573694,
        -0.7403318,
        0.6894661,
        1.2930194,
        -0.50762254,
        0.3764043,
        1.7118555,
        -0.30229342,
        0.3290874,
        -0.051267955,
    ];
    let actual_long = model.security_features(&long_input, &control).unwrap();
    assert_eq!(actual_long.len(), expected_long.len());
    for (a, b) in actual_long.iter().zip(expected_long) {
        assert!(
            (a - b).abs() < 0.02,
            "long technical feature differs from CPU reference"
        );
    }
    assert!(!model.generate("1", 4).unwrap().is_empty());
    let again = model.security_features(input, &control).unwrap();
    assert_eq!(actual, again);
    assert!(matches!(
        model.security_features("", &control),
        Err(InferenceError::InvalidInput)
    ));
    assert!(matches!(
        model.security_features(&"x".repeat(16_385), &control),
        Err(InferenceError::InvalidInput)
    ));
    assert!(matches!(
        model.security_features(&"x ".repeat(1025), &control),
        Err(InferenceError::ContextLimit)
    ));
    control.cancel();
    assert!(matches!(
        model.security_features(input, &control),
        Err(InferenceError::Cancelled)
    ));
    native::exercise_security_abort_callback(&fixture(&path));
}

#[test]
fn configuration_rejects_unbounded_resources_and_requires_explicit_fallback() {
    let mut config = Configuration::default();
    assert_eq!(config.effective_device(false), Ok(Device::Cpu));
    config.device = Device::Gpu;
    assert_eq!(
        config.effective_device(false),
        Err(InferenceError::UnsupportedDevice)
    );
    #[cfg(not(feature = "llama-vulkan"))]
    assert!(matches!(
        load(&fixture(Path::new("unused")), config),
        Err(InferenceError::UnsupportedDevice)
    ));
    config.allow_cpu_fallback = true;
    assert_eq!(config.effective_device(false), Ok(Device::Cpu));
    assert_eq!(config.effective_device(true), Ok(Device::Gpu));
    config.context_tokens = 8193;
    assert_eq!(
        config.effective_device(false),
        Err(InferenceError::InvalidConfiguration)
    );
    config.context_tokens = 8;
    config.threads = 0;
    assert_eq!(
        config.effective_device(false),
        Err(InferenceError::InvalidConfiguration)
    );
    config.threads = 17;
    assert_eq!(
        config.effective_device(false),
        Err(InferenceError::InvalidConfiguration)
    );
}

#[cfg(feature = "llama-vulkan")]
#[test]
#[ignore = "requires FDEC_TEST_GGUF and a deliberately selected local Vulkan implementation"]
fn vulkan_load_and_generate_on_technical_model() {
    let path = std::env::var_os("FDEC_TEST_GGUF").expect("technical GGUF fixture is required");
    let config = Configuration {
        device: Device::Gpu,
        ..Configuration::default()
    };
    let mut model = load(&fixture(Path::new(&path)), config).expect("Vulkan model load");
    assert_eq!(model.effective_device(), Device::Gpu);
    let active = Control::new(std::time::Instant::now() + std::time::Duration::from_secs(5));
    assert!(model.generate_controlled("1", 4, &active).is_ok());
    active.cancel();
    assert!(matches!(
        model.generate_controlled("1", 4, &active),
        Err(InferenceError::Cancelled)
    ));
    assert!(!model.tokenize("1").unwrap().is_empty());
    let first = model.generate("1", 4).unwrap();
    assert!(!first.is_empty());
    assert_eq!(first, model.generate("1", 4).unwrap());
}

#[cfg(feature = "llama-vulkan")]
#[test]
#[ignore = "requires FDEC_TEST_GGUF and an isolated process with no eligible Vulkan device"]
fn unavailable_vulkan_requires_explicit_cpu_fallback() {
    let path = std::env::var_os("FDEC_TEST_GGUF").expect("technical GGUF fixture is required");
    assert!(
        !native::gpu_available(),
        "this test requires an unavailable Vulkan implementation"
    );
    let mut config = Configuration {
        device: Device::Gpu,
        ..Configuration::default()
    };
    let admitted = fixture(Path::new(&path));
    assert!(matches!(
        load(&admitted, config),
        Err(InferenceError::UnsupportedDevice)
    ));
    config.allow_cpu_fallback = true;
    let mut model = load(&admitted, config).unwrap();
    assert_eq!(model.effective_device(), Device::Cpu);
    assert!(!model.generate("1", 4).unwrap().is_empty());
}

#[cfg(all(feature = "llama-cpp", target_os = "linux"))]
#[allow(unsafe_code)]
#[test]
#[ignore = "requires FDEC_TEST_GGUF pointing to a locally generated random-weight technical model"]
fn cpu_loads_a_sealed_linux_file_descriptor() {
    use std::ffi::{CString, c_char, c_int};
    use std::io::{Seek, SeekFrom, Write};
    use std::os::fd::{AsRawFd, FromRawFd};

    unsafe extern "C" {
        fn memfd_create(name: *const c_char, flags: u32) -> c_int;
        fn fcntl(fd: c_int, command: c_int, ...) -> c_int;
    }
    const MFD_CLOEXEC: u32 = 0x0001;
    const MFD_ALLOW_SEALING: u32 = 0x0002;
    const F_ADD_SEALS: c_int = 1033;
    const F_GET_SEALS: c_int = 1034;
    const ALL_SEALS: c_int = 0x000f;

    let path = std::env::var_os("FDEC_TEST_GGUF").expect("technical GGUF fixture is required");
    let name = CString::new("fdec-022-technical-model").unwrap();
    // On success memfd_create returns a new owned descriptor, transferred once
    // to File. The source fixture is copied, never modified or admitted.
    let fd = unsafe { memfd_create(name.as_ptr(), MFD_CLOEXEC | MFD_ALLOW_SEALING) };
    assert!(fd >= 0, "memfd_create failed");
    let mut snapshot = unsafe { std::fs::File::from_raw_fd(fd) };
    std::io::copy(&mut std::fs::File::open(path).unwrap(), &mut snapshot).unwrap();
    // These kernel seals prevent future writes, truncation, extension and seal
    // removal, including through other handles to this in-memory object.
    assert_eq!(
        unsafe { fcntl(snapshot.as_raw_fd(), F_ADD_SEALS, ALL_SEALS) },
        0
    );
    let seals = unsafe { fcntl(snapshot.as_raw_fd(), F_GET_SEALS) };
    assert!(seals >= 0, "F_GET_SEALS failed");
    assert_eq!(seals & ALL_SEALS, ALL_SEALS);
    let mut writable_handle = snapshot.try_clone().unwrap();
    writable_handle.seek(SeekFrom::Start(0)).unwrap();
    assert!(writable_handle.write_all(b"x").is_err());

    let path = format!("/proc/self/fd/{}", snapshot.as_raw_fd());
    let admitted = AdmittedModel {
        path: path.into(),
        lease: Arc::new(snapshot),
        evaluated_prompt: None,
    };
    let lease = Arc::downgrade(&admitted.lease);
    let mut model = load(&admitted, Configuration::default()).expect("sealed model load");
    drop(admitted);
    assert!(
        lease.upgrade().is_some(),
        "model must retain the sealed descriptor"
    );
    assert!(!model.tokenize("1").unwrap().is_empty());
    let first = model.generate("1", 4).unwrap();
    assert!(!first.is_empty());
    assert_eq!(first, model.generate("1", 4).unwrap());
    drop(model);
    assert!(
        lease.upgrade().is_none(),
        "model must release its descriptor"
    );
}

#[cfg(not(feature = "llama-cpp"))]
#[test]
fn disabled_backend_fails_closed_without_exposing_the_path() {
    let error = match load(
        &fixture(Path::new("private-example-path")),
        Configuration::default(),
    ) {
        Ok(_) => panic!("disabled backend unexpectedly loaded a model"),
        Err(error) => error,
    };
    assert_eq!(error, InferenceError::BackendUnavailable);
    assert!(!error.to_string().contains("private-example-path"));
}

#[cfg(feature = "llama-cpp")]
#[test]
fn missing_and_malformed_local_models_fail_without_echoing_paths() {
    use std::io::Write;
    let path = std::env::temp_dir().join(format!(
        "fdec-022-invalid-{}-{}.gguf",
        std::process::id(),
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap()
            .as_nanos()
    ));
    assert!(matches!(
        load(&fixture(&path), Configuration::default()),
        Err(InferenceError::ModelUnavailable)
    ));
    let mut f = std::fs::OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(&path)
        .unwrap();
    f.write_all(b"GGUF\x00invalid-technical-fixture").unwrap();
    drop(f);
    let result = load(&fixture(&path), Configuration::default());
    assert!(matches!(result, Err(InferenceError::InvalidModel)));
    let mismatched = AdmittedModel {
        path: path.clone(),
        lease: fixture(Path::new("missing")).lease,
        #[cfg(windows)]
        windows_snapshot: None,
        evaluated_prompt: None,
    };
    assert!(matches!(
        load(&mismatched, Configuration::default()),
        Err(InferenceError::ModelUnavailable)
    ));
    std::fs::remove_file(path).unwrap();
}

#[cfg(feature = "llama-cpp")]
#[test]
#[ignore = "requires FDEC_TEST_GGUF pointing to a locally generated random-weight technical model"]
fn cpu_load_tokenize_and_generate_deterministically_on_technical_model() {
    let path = std::env::var_os("FDEC_TEST_GGUF").expect("technical GGUF fixture is required");
    let admitted = fixture(Path::new(&path));
    native::exercise_abort_callback(&admitted);
    let mut model = load(&admitted, Configuration::default()).expect("technical model load");
    drop(admitted);
    #[cfg(windows)]
    assert!(
        std::fs::OpenOptions::new().write(true).open(&path).is_err(),
        "loaded model must retain the read-only sharing lease"
    );
    #[cfg(windows)]
    {
        use std::os::windows::fs::OpenOptionsExt;
        assert!(
            std::fs::OpenOptions::new()
                .access_mode(0x0001_0000) // DELETE: needed to rename or remove the file.
                .open(&path)
                .is_err(),
            "loaded model must prevent delete access"
        );
    }
    assert_eq!(model.effective_device(), Device::Cpu);
    let control = Control::new(std::time::Instant::now() + std::time::Duration::from_secs(5));
    control.cancel();
    assert!(matches!(
        model.generate_controlled("1", 4, &control),
        Err(InferenceError::Cancelled)
    ));
    let active = Control::new(std::time::Instant::now() + std::time::Duration::from_secs(5));
    assert!(model.generate_controlled("1", 4, &active).is_ok());
    let first_tokens = model.tokenize("1").expect("tokenize");
    assert!(!first_tokens.is_empty());
    assert_eq!(first_tokens, model.tokenize("1").expect("repeat tokenize"));
    let first = model.generate("1", 4).expect("generate");
    assert!(!first.is_empty());
    let bounded = model.generate_checked("1", 1).expect("bounded generation");
    assert!(!bounded.bytes.is_empty());
    assert_eq!(bounded.finish_reason, FinishReason::TokenLimit);
    assert_eq!(first, model.generate("1", 4).expect("repeat generate"));
    assert_eq!(model.generate("", 4), Err(InferenceError::InvalidInput));
    assert_eq!(model.generate("1", 0), Err(InferenceError::InvalidInput));
    assert_eq!(
        model.tokenize(&"1 ".repeat(1024)),
        Err(InferenceError::ContextLimit)
    );
    assert_eq!(
        model.generate(&"1 ".repeat(1024), 4),
        Err(InferenceError::ContextLimit)
    );
    assert_eq!(
        model.tokenize(&"x".repeat(MAX_INPUT_BYTES + 1)),
        Err(InferenceError::InvalidInput)
    );
    assert_eq!(
        first,
        model.generate("1", 4).expect("generate after rejection")
    );
    drop(model);
    #[cfg(windows)]
    assert!(
        std::fs::OpenOptions::new().write(true).open(&path).is_ok(),
        "the sharing lease must be released after the model is dropped"
    );
    #[cfg(windows)]
    {
        use std::os::windows::fs::OpenOptionsExt;
        assert!(
            std::fs::OpenOptions::new()
                .access_mode(0x0001_0000)
                .open(&path)
                .is_ok()
        );
    }
}
