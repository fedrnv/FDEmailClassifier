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
