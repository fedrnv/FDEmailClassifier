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
