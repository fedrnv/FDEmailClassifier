use super::*;
use std::path::Path;

fn fixture(path: &Path) -> AdmittedModel {
    AdmittedModel { path: path.into() }
}

#[test]
fn configuration_rejects_unbounded_resources_and_requires_explicit_fallback() {
    let mut config = Configuration::default();
    assert_eq!(config.effective_device(), Ok(Device::Cpu));
    config.device = Device::Gpu;
    assert_eq!(
        config.effective_device(),
        Err(InferenceError::UnsupportedDevice)
    );
    assert!(matches!(
        load(&fixture(Path::new("unused")), config),
        Err(InferenceError::UnsupportedDevice)
    ));
    config.allow_cpu_fallback = true;
    assert_eq!(config.effective_device(), Ok(Device::Cpu));
    config.context_tokens = 8193;
    assert_eq!(
        config.effective_device(),
        Err(InferenceError::InvalidConfiguration)
    );
    config.context_tokens = 8;
    config.threads = 0;
    assert_eq!(
        config.effective_device(),
        Err(InferenceError::InvalidConfiguration)
    );
    config.threads = 17;
    assert_eq!(
        config.effective_device(),
        Err(InferenceError::InvalidConfiguration)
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
    std::fs::remove_file(path).unwrap();
}

#[cfg(feature = "llama-cpp")]
#[test]
#[ignore = "requires FDEC_TEST_GGUF pointing to a locally generated random-weight technical model"]
fn cpu_load_tokenize_and_generate_deterministically_on_technical_model() {
    let path = std::env::var_os("FDEC_TEST_GGUF").expect("technical GGUF fixture is required");
    let mut model =
        load(&fixture(Path::new(&path)), Configuration::default()).expect("technical model load");
    assert_eq!(model.effective_device(), Device::Cpu);
    let first_tokens = model.tokenize("1").expect("tokenize");
    assert!(!first_tokens.is_empty());
    assert_eq!(first_tokens, model.tokenize("1").expect("repeat tokenize"));
    let first = model.generate("1", 4).expect("generate");
    assert!(!first.is_empty());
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
}
