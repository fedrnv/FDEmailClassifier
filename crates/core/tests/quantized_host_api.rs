#![cfg(all(
    target_os = "linux",
    target_pointer_width = "64",
    feature = "llama-cpp-shared-lora"
))]

use fdemailclassifier_core::classifier::Settings;
use fdemailclassifier_core::email::PreparedEmail;
use fdemailclassifier_core::inference::Configuration;
use fdemailclassifier_core::models::{
    ModelDigest, RegistryError,
    selected::{
        manifest::ManifestSelection,
        use_authority::{SignedUseInputs, UseContext},
    },
};
use fdemailclassifier_core::runtime::{
    Limits,
    selected::{
        SelectedModelProfile,
        quantized_host_v1::{HostCandidate, HostRegistry, HostUsePair},
    },
};

// Compiled as an external crate. The genuine execution tests live in the
// synthetic fixture module; this proves all required public names and types
// are usable without crate-private access.
#[allow(dead_code, clippy::too_many_arguments)]
fn external_complete_flow<F>(
    registry: &HostRegistry,
    selected: &ManifestSelection,
    manifest: &[u8],
    description: &[u8],
    original: &SignedUseInputs<'_>,
    derivative: &SignedUseInputs<'_>,
    lineage: &[u8],
    profile: SelectedModelProfile,
    source: F,
    email: PreparedEmail,
    exact_email: &PreparedEmail,
    adaptive: bool,
) -> Result<(), Box<dyn std::error::Error>>
where
    F: FnMut() -> Result<HostUsePair, RegistryError> + Send + 'static,
{
    let candidate = HostCandidate::prepare(
        registry,
        selected,
        manifest,
        description,
        original,
        derivative,
        lineage,
        profile,
    )?;
    let small = Configuration {
        context_tokens: 1024,
        ..Configuration::default()
    };
    let limits = Limits::new(
        1,
        std::time::Duration::from_secs(10),
        std::time::Duration::from_secs(60),
    )?;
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
        )?
    } else {
        candidate.start(source, Box::new(()), small, limits)?
    };
    let mut request = session.submit(email, Settings::new(1)?, true)?;
    let _cancellation = request.cancellation_handle();
    let receipt = request.take_receipt().ok_or("missing receipt")?;
    let result = receipt.bind(request.wait()?, exact_email)?;
    let _classification = result.classification()?;
    let recheck = result.begin_recheck(&session)?;
    let _cancellation = recheck.cancellation_handle();
    recheck.wait()?;
    Ok(())
}

#[test]
fn external_host_registry_works_after_exec() {
    let registry = HostRegistry::new(&std::env::temp_dir(), 1, 1).unwrap();
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    if std::env::var_os("FDEC_HOST_EXEC_CHILD").is_none() {
        let output = std::process::Command::new(std::env::current_exe().unwrap())
            .args(["--exact", "external_host_registry_works_after_exec"])
            .env("FDEC_HOST_EXEC_CHILD", "1")
            .output()
            .unwrap();
        assert!(output.status.success());
    }
}

fn inputs<'a>(
    grant: &'a [u8],
    status: &'a [u8],
    key: &'a [u8; 32],
    signature: &'a [u8; 64],
    context: &'a UseContext,
) -> SignedUseInputs<'a> {
    SignedUseInputs {
        issuer_public_key: key,
        grant_bytes: grant,
        grant_signature: signature,
        status_bytes: status,
        status_signature: signature,
        context,
    }
}

#[test]
fn external_host_checks_both_document_sizes_before_copying() {
    let digest = ModelDigest::parse(&"00".repeat(32)).unwrap();
    let context = UseContext {
        manifest_digest: digest,
        description_digest: digest,
        installation_digest: digest,
        status_digest: digest,
        minimum_status_revision: 0,
        now_utc_seconds: 0,
        maximum_status_age_seconds: 0,
        maximum_grant_lifetime_seconds: 0,
    };
    let key = [0; 32];
    let signature = [0; 64];
    let good = inputs(&[], &[], &key, &signature, &context);
    let grant = vec![0; 4097];
    let status = vec![0; 96 * 1024 + 1];
    assert!(HostUsePair::new(&good, &good).is_ok());
    for bad in [
        inputs(&grant, &[], &key, &signature, &context),
        inputs(&[], &status, &key, &signature, &context),
    ] {
        assert!(matches!(
            HostUsePair::new(&bad, &good),
            Err(RegistryError::ValidationRejected)
        ));
        assert!(matches!(
            HostUsePair::new(&good, &bad),
            Err(RegistryError::ValidationRejected)
        ));
    }
}
