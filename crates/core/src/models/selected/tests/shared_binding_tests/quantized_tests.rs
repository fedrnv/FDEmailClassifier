use super::*;
use crate::models::selected::manifest::shared::quantized::QuantizedFormat;

pub(super) fn lineage(
    manifest: &[u8],
    ids: &SelectedIdentities,
    adapters: [ModelDigest; 2],
    derivative: ModelDigest,
) -> serde_json::Value {
    json!({
        "schema":"fdec-quantized-shared-lineage/v1",
        "original_manifest_sha256":format!("{:x}", Sha256::digest(manifest)),
        "original_base":{"sha256":ids.base_encoder.to_hex(),"size":2},
        "derivative":{"sha256":derivative.to_hex(),"size":19},
        "format":"Q8_0",
        "adapter_833":{"sha256":adapters[0].to_hex(),"size":19},
        "adapter_1234":{"sha256":adapters[1].to_hex(),"size":26},
    })
}

pub(super) fn derivative_use(record: &[u8], description: &[u8]) -> SyntheticUse {
    let mut signed = signed_use(record, description);
    let mut grant: serde_json::Value = serde_json::from_slice(&signed.grant).unwrap();
    grant["grant_id"] = json!("b".repeat(64));
    signed.grant = serde_json::to_vec(&grant).unwrap();
    signed.resign();
    signed
}

pub(super) fn set_revoked(original: &mut SyntheticUse, derived: &mut SyntheticUse, grant: &str) {
    for signed in [original, derived] {
        let mut status: serde_json::Value = serde_json::from_slice(&signed.status).unwrap();
        status["revoked_grants"] = json!([grant.repeat(64)]);
        signed.status = serde_json::to_vec(&status).unwrap();
        signed.resign();
    }
}

#[test]
fn quantized_profiles_retain_only_requested_immutable_components() {
    let (mut cache, ids, description, manifest, adapters) = fixture();
    let derivative = cache.put("gguf", b"synthetic q8 model!");
    let bytes = sign_manifest(manifest);
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let signed = signed_use(&bytes, &description);
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, 8192, 65536).unwrap();
    let metadata_charge = {
        let original = shared
            .prepare(&registry, &description, &signed.inputs(), profile(4))
            .unwrap();
        let used = registry.budget_status().unwrap().used_bytes;
        drop(original);
        used - 2
    };
    for format in ["Q8_0", "Q4_K_M", "Q5_K_M"] {
        let mut document = lineage(&bytes, &ids, adapters, derivative);
        document["format"] = json!(format);
        let record = serde_json::to_vec(&document).unwrap();
        let derived = derivative_use(&record, &description);
        for mask in 1..8 {
            let mut prepared = shared
                .prepare_quantized(
                    &registry,
                    &description,
                    &signed.inputs(),
                    &derived.inputs(),
                    &record,
                    profile(mask),
                )
                .unwrap();
            let checked = prepared.checked().unwrap();
            assert_eq!(checked.profile().unwrap(), profile(mask));
            assert_eq!(
                checked.format().unwrap(),
                match format {
                    "Q8_0" => QuantizedFormat::Q8_0,
                    "Q4_K_M" => QuantizedFormat::Q4KM,
                    "Q5_K_M" => QuantizedFormat::Q5KM,
                    _ => unreachable!(),
                }
            );
            assert!(checked.base().unwrap() == (derivative, 19));
            let snapshot = checked.test_snapshot(0).unwrap().unwrap();
            assert_eq!(fs::read(snapshot.path()).unwrap(), b"synthetic q8 model!");
            assert!(
                fs::OpenOptions::new()
                    .write(true)
                    .open(snapshot.path())
                    .and_then(|mut f| std::io::Write::write_all(&mut f, b"x"))
                    .is_err()
            );
            for index in 0..2 {
                assert_eq!(
                    checked.adapter(index).unwrap().is_some(),
                    mask & (1 << index) != 0
                );
                assert_eq!(
                    checked.test_snapshot(index + 1).unwrap().is_some(),
                    mask & (1 << index) != 0
                );
            }
            let expected =
                19 + if mask & 1 != 0 { 19 } else { 0 } + if mask & 2 != 0 { 26 } else { 0 };
            let used = registry.budget_status().unwrap().used_bytes;
            assert_eq!(used, metadata_charge + expected);
            prepared
                .recheck(&signed.inputs(), &derived.inputs())
                .unwrap();
            drop(prepared);
            assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
        }
    }
    // The second adapter cannot fit; all partial reservations must roll back.
    let record = serde_json::to_vec(&lineage(&bytes, &ids, adapters, derivative)).unwrap();
    let derived = derivative_use(&record, &description);
    let limited = SelectedRegistry::with_shared_linux_model_snapshots(
        &cache.root,
        8192,
        metadata_charge + 19 + 19,
    )
    .unwrap();
    assert!(matches!(
        shared.prepare_quantized(
            &limited,
            &description,
            &signed.inputs(),
            &derived.inputs(),
            &record,
            profile(7)
        ),
        Err(RegistryError::BudgetExceeded)
    ));
    assert_eq!(limited.budget_status().unwrap().used_bytes, 0);
}

#[test]
fn quantized_lineage_rejects_mutation_and_wrong_scope() {
    for format in ["Q8_0", "Q4_K_M", "Q5_K_M"] {
        check_lineage_rejects_mutation_and_wrong_scope(format);
    }
}

fn check_lineage_rejects_mutation_and_wrong_scope(format: &str) {
    let (mut cache, ids, description, manifest, adapters) = fixture();
    let derivative = cache.put("gguf", b"synthetic q8 model!");
    let bytes = sign_manifest(manifest);
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let signed = signed_use(&bytes, &description);
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, 8192, 65536).unwrap();
    let mut good = lineage(&bytes, &ids, adapters, derivative);
    good["format"] = json!(format);
    let record = serde_json::to_vec(&good).unwrap();
    let derived = derivative_use(&record, &description);
    let attempt = |value: &serde_json::Value| {
        let changed = serde_json::to_vec(value).unwrap();
        let grant = derivative_use(&changed, &description);
        shared
            .prepare_quantized(
                &registry,
                &description,
                &signed.inputs(),
                &grant.inputs(),
                &changed,
                profile(7),
            )
            .is_err()
    };
    for (field, value) in [
        ("schema", json!("other")),
        ("format", json!("Q2_K")),
        ("format", json!("Q5_K")),
        ("format", json!("q5_k_m")),
        ("format", json!("Q5_K_M ")),
        ("original_manifest_sha256", json!("0".repeat(64))),
        ("extra", json!(true)),
    ] {
        let mut changed = good.clone();
        changed[field] = value;
        assert!(attempt(&changed));
    }
    // A recognized format is still part of the separately signed record:
    // relabelling it while reusing the old signed grant must fail.
    let mut relabelled = good.clone();
    relabelled["format"] = json!(if format == "Q5_K_M" { "Q8_0" } else { "Q5_K_M" });
    let relabelled = serde_json::to_vec(&relabelled).unwrap();
    assert!(
        shared
            .prepare_quantized(
                &registry,
                &description,
                &signed.inputs(),
                &derived.inputs(),
                &relabelled,
                profile(7),
            )
            .is_err()
    );
    for (group, field, value) in [
        ("original_base", "size", json!(3)),
        ("original_base", "sha256", json!("0".repeat(64))),
        ("derivative", "sha256", json!(ids.base_encoder.to_hex())),
        ("derivative", "size", json!(20)),
        ("adapter_833", "sha256", json!(adapters[1].to_hex())),
        ("adapter_1234", "size", json!(27)),
    ] {
        let mut changed = good.clone();
        changed[group][field] = value;
        assert!(attempt(&changed));
    }
    let mut duplicate = String::from_utf8(record.clone()).unwrap();
    duplicate = duplicate.replacen("\"format\":", "\"format\":\"Q8_0\",\"format\":", 1);
    let duplicated = duplicate.into_bytes();
    let grant = derivative_use(&duplicated, &description);
    assert!(
        shared
            .prepare_quantized(
                &registry,
                &description,
                &signed.inputs(),
                &grant.inputs(),
                &duplicated,
                profile(1)
            )
            .is_err()
    );
    assert!(
        shared
            .prepare_quantized(
                &registry,
                &description,
                &signed.inputs(),
                &signed.inputs(),
                &record,
                profile(1)
            )
            .is_err()
    );
    // Each alternate grant is independently valid, but cannot be paired with
    // the original grant under a different host trust observation.
    let assert_scope_rejected = |other: &SyntheticUse| {
        assert_eq!(other.inputs().verify_language("und"), Ok(()));
        assert!(
            shared
                .prepare_quantized(
                    &registry,
                    &description,
                    &signed.inputs(),
                    &other.inputs(),
                    &record,
                    profile(1)
                )
                .is_err()
        );
    };
    let mut other_status = derivative_use(&record, &description);
    other_status.replace_status(6, false);
    assert_scope_rejected(&other_status);
    let other_description = derivative_use(&record, b"other synthetic description");
    assert_scope_rejected(&other_description);
    let mut other_installation = derivative_use(&record, &description);
    let mut grant: serde_json::Value = serde_json::from_slice(&other_installation.grant).unwrap();
    let mut status: serde_json::Value = serde_json::from_slice(&other_installation.status).unwrap();
    grant["installation_sha256"] = json!("c".repeat(64));
    status["installation_sha256"] = json!("c".repeat(64));
    other_installation.grant = serde_json::to_vec(&grant).unwrap();
    other_installation.status = serde_json::to_vec(&status).unwrap();
    other_installation.context.installation_digest = ModelDigest::parse(&"c".repeat(64)).unwrap();
    other_installation.resign();
    assert_scope_rejected(&other_installation);
    let mut other_issuer = derivative_use(&record, &description);
    {
        use ed25519_dalek::{Signer, SigningKey};
        let key = SigningKey::from_bytes(&[8; 32]);
        let sign = |domain: &[u8], bytes: &[u8]| {
            let mut message = domain.to_vec();
            message.extend_from_slice(bytes);
            key.sign(&message).to_bytes()
        };
        other_issuer.public_key = key.verifying_key().to_bytes();
        other_issuer.grant_signature = sign(b"fdec-private-use-grant/v2\0", &other_issuer.grant);
        other_issuer.status_signature = sign(b"fdec-private-use-status/v1\0", &other_issuer.status);
    }
    assert_scope_rejected(&other_issuer);
    let mut wrong = derivative_use(&record, &description);
    wrong.context.now_utc_seconds += 1;
    assert!(
        shared
            .prepare_quantized(
                &registry,
                &description,
                &signed.inputs(),
                &wrong.inputs(),
                &record,
                profile(1)
            )
            .is_err()
    );
    wrong = derivative_use(&record, &description);
    wrong.set_languages(json!(["de"]));
    assert!(
        shared
            .prepare_quantized(
                &registry,
                &description,
                &signed.inputs(),
                &wrong.inputs(),
                &record,
                profile(1)
            )
            .is_err()
    );
    let mut bad_signature = derived.inputs();
    bad_signature.grant_signature = &[0; 64];
    assert!(
        shared
            .prepare_quantized(
                &registry,
                &description,
                &signed.inputs(),
                &bad_signature,
                &record,
                profile(1)
            )
            .is_err()
    );
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[test]
fn quantized_recheck_invalidates_on_either_revocation_or_scope_change() {
    for format in ["Q8_0", "Q4_K_M", "Q5_K_M"] {
        check_recheck_invalidates_on_either_revocation_or_scope_change(format);
    }
}

fn check_recheck_invalidates_on_either_revocation_or_scope_change(format: &str) {
    let (mut cache, ids, description, manifest, adapters) = fixture();
    let derivative = cache.put("gguf", b"synthetic q8 model!");
    let bytes = sign_manifest(manifest);
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let mut record = lineage(&bytes, &ids, adapters, derivative);
    record["format"] = json!(format);
    let record = serde_json::to_vec(&record).unwrap();
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, 8192, 65536).unwrap();
    for revoked in ["a", "b"] {
        let mut original = signed_use(&bytes, &description);
        let mut derived = derivative_use(&record, &description);
        let mut prepared = shared
            .prepare_quantized(
                &registry,
                &description,
                &original.inputs(),
                &derived.inputs(),
                &record,
                profile(7),
            )
            .unwrap();
        set_revoked(&mut original, &mut derived, revoked);
        assert!(
            prepared
                .recheck(&original.inputs(), &derived.inputs())
                .is_err()
        );
        assert!(prepared.checked().is_err());
        original = signed_use(&bytes, &description);
        derived = derivative_use(&record, &description);
        prepared
            .recheck(&original.inputs(), &derived.inputs())
            .unwrap();
        assert!(prepared.checked().is_ok());
        let mut replacement = derivative_use(&record, &description);
        let mut grant: serde_json::Value = serde_json::from_slice(&replacement.grant).unwrap();
        grant["evidence_sha256"] = json!("f".repeat(64));
        replacement.grant = serde_json::to_vec(&grant).unwrap();
        replacement.resign();
        assert_eq!(replacement.inputs().verify_language("und"), Ok(()));
        assert!(
            prepared
                .recheck(&original.inputs(), &replacement.inputs())
                .is_err()
        );
        assert!(prepared.checked().is_err());
        drop(prepared);
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[test]
fn quantized_descendant_forgery_cannot_rebind_original_manifest() {
    use crate::models::selected::manifest::shared::quantized::{
        test_forge_original_adapter, test_forge_original_base,
    };
    let (mut cache, ids, description, manifest, adapters) = fixture();
    let derivative = cache.put("gguf", b"synthetic q8 model!");
    let bytes = sign_manifest(manifest);
    let record = serde_json::to_vec(&lineage(&bytes, &ids, adapters, derivative)).unwrap();
    let original = signed_use(&bytes, &description);
    let derived = derivative_use(&record, &description);
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, 8192, 65536).unwrap();
    let mut selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    test_forge_original_base(&mut selected, derivative, 19);
    let forged = SharedSelection::from_selection(&selected, &bytes).unwrap();
    assert!(matches!(
        forged.prepare(&registry, &description, &original.inputs(), profile(4)),
        Err(RegistryError::IntegrityMismatch)
    ));
    assert!(matches!(
        forged.prepare_quantized(
            &registry,
            &description,
            &original.inputs(),
            &derived.inputs(),
            &record,
            profile(4)
        ),
        Err(RegistryError::IntegrityMismatch)
    ));
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let mut forged = SharedSelection::from_selection(&selected, &bytes).unwrap();
    test_forge_original_adapter(&mut forged, derivative, 19);
    assert!(matches!(
        forged.prepare(&registry, &description, &original.inputs(), profile(1)),
        Err(RegistryError::IntegrityMismatch)
    ));
    assert!(matches!(
        forged.prepare_quantized(
            &registry,
            &description,
            &original.inputs(),
            &derived.inputs(),
            &record,
            profile(1)
        ),
        Err(RegistryError::IntegrityMismatch)
    ));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[test]
#[allow(unsafe_code)]
fn quantized_fork_rejects_existing_checked_view_and_preparation() {
    unsafe extern "C" {
        fn fork() -> i32;
        fn waitpid(pid: i32, status: *mut i32, options: i32) -> i32;
        fn _exit(status: i32) -> !;
    }
    let (mut cache, ids, description, manifest, adapters) = fixture();
    let derivative = cache.put("gguf", b"synthetic q8 model!");
    let bytes = sign_manifest(manifest);
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let record = serde_json::to_vec(&lineage(&bytes, &ids, adapters, derivative)).unwrap();
    let original = signed_use(&bytes, &description);
    let derived = derivative_use(&record, &description);
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, 8192, 65536).unwrap();
    let prepared = shared
        .prepare_quantized(
            &registry,
            &description,
            &original.inputs(),
            &derived.inputs(),
            &record,
            profile(7),
        )
        .unwrap();
    let checked = prepared.checked().unwrap();
    let child = unsafe { fork() };
    assert!(child >= 0);
    if child == 0 {
        let denied =
            checked.base().is_err() && checked.format().is_err() && prepared.checked().is_err();
        drop(prepared);
        unsafe { _exit(if denied { 0 } else { 1 }) }
    }
    let mut status = 0;
    assert_eq!(unsafe { waitpid(child, &mut status, 0) }, child);
    assert_eq!(status, 0);
    assert!(checked.base().is_ok());
    drop(prepared);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}
