//! Test-only bridge. Synthetic signatures do not admit a model.
use super::*;
use crate::models::selected::{
    SelectedRegistry,
    manifest::{ManifestSelection, native_preparation},
    use_authority::{SignedUseInputs, UseContext},
};
use std::{fs, path::PathBuf};

const TECHNICAL_SHA: &str = "734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6";
const TECHNICAL_SIZE: u64 = 15_676_512;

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
    let candidate = selection
        .prepare_language_bound_preliminary_use(&registry, &description, &signed)
        .unwrap();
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
    let binding = SelectedExecutionBinding::from_observation(prepared.observation);
    for role in [
        Component::Provider833,
        Component::Provider1234,
        Component::BaseEncoder,
    ] {
        assert!(candidate.component_digest(role) == ModelDigest::parse(TECHNICAL_SHA).unwrap());
    }
    #[cfg(target_os = "linux")]
    let weak = [
        Arc::downgrade(&prepared.models.provider_833()._lease),
        Arc::downgrade(&prepared.models.provider_1234()._lease),
        Arc::downgrade(&prepared.models.base_encoder()._lease),
    ];
    #[cfg(windows)]
    let weak = [
        Arc::downgrade(prepared.models.provider_833()),
        Arc::downgrade(prepared.models.provider_1234()),
        Arc::downgrade(prepared.models.base_encoder()),
    ];
    let native_preparation::PreparedNative {
        observation: _,
        models,
        prompt_833,
        prompt_1234,
        spam_head,
        phishing_head,
        spam_calibration,
        phishing_calibration,
    } = prepared;
    // This construction exists solely inside this test. It deliberately
    // bypasses real admission and cannot be reached from a normal build.
    let bundle = AdmittedSelectedBundle {
        provider_833: test_model(models.provider_833(), Some(prompt_833)),
        provider_1234: test_model(models.provider_1234(), Some(prompt_1234)),
        base_encoder: test_model(models.base_encoder(), None),
        spam_head,
        phishing_head,
        spam_calibration,
        phishing_calibration,
        language: observation.language().to_owned(),
        execution_binding: binding,
    };
    drop(models);
    let runtime = SelectedRuntime::start(
        bundle,
        Configuration {
            context_tokens: 2048,
            ..Configuration::default()
        },
        Limits::new(1, Duration::from_secs(30), Duration::from_secs(60)).unwrap(),
    )
    .unwrap();
    drop(candidate);
    assert!(weak.iter().all(|lease| lease.upgrade().is_some()));
    assert_eq!(registry.budget_status().unwrap().used_bytes, size * 3);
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
    assert_eq!(GLOBAL_BUDGET.get().unwrap().0.lock().unwrap().sessions, 0);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    assert_eq!(registry.view().unwrap().revision(), 0);
}
