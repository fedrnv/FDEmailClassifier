use super::quantized_tests::{derivative_use, lineage, set_revoked};
use super::*;
use crate::models::selected::manifest::shared::quantized::{
    QuantizedExecutionIdentity, test_panic_during_identity,
};

fn record(
    manifest: &[u8],
    ids: &SelectedIdentities,
    adapters: [ModelDigest; 2],
    derivative: ModelDigest,
    format: &str,
) -> Vec<u8> {
    let mut value = lineage(manifest, ids, adapters, derivative);
    value["format"] = json!(format);
    serde_json::to_vec(&value).unwrap()
}

fn reject_valid_other(
    shared: &SharedSelection<'_>,
    registry: &SelectedRegistry,
    description: &[u8],
    original: &SyntheticUse,
    derived: &SyntheticUse,
    record: &[u8],
    mask: u8,
    expected: &QuantizedExecutionIdentity,
) {
    let mut prepared = shared
        .prepare_quantized(
            registry,
            description,
            &original.inputs(),
            &derived.inputs(),
            record,
            profile(mask),
        )
        .unwrap();
    // Both candidates are independently valid; the mismatch must occur at
    // identity comparison, not because a forged record was rejected first.
    assert!(prepared.checked().is_ok());
    let own = prepared
        .execution_identity(&original.inputs(), &derived.inputs())
        .unwrap();
    prepared
        .recheck_identity(&original.inputs(), &derived.inputs(), &own)
        .unwrap();
    assert_eq!(
        prepared.recheck_identity(&original.inputs(), &derived.inputs(), expected),
        Err(RegistryError::IntegrityMismatch)
    );
    assert!(prepared.checked().is_err());
    prepared
        .recheck(&original.inputs(), &derived.inputs())
        .unwrap();
}

#[test]
fn quantized_identity_covers_formats_profiles_and_exact_derivative() {
    let (mut cache, ids, description, manifest, adapters) = fixture();
    let first = cache.put("gguf", b"synthetic q8 model!");
    let other = cache.put("gguf", b"synthetic q5 model!");
    let bytes = sign_manifest(manifest);
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, 8192, 65536).unwrap();
    let original = signed_use(&bytes, &description);
    let initial_record = record(&bytes, &ids, adapters, first, "Q8_0");
    let initial_use = derivative_use(&initial_record, &description);
    let mut initial = shared
        .prepare_quantized(
            &registry,
            &description,
            &original.inputs(),
            &initial_use.inputs(),
            &initial_record,
            profile(7),
        )
        .unwrap();
    let expected = initial
        .execution_identity(&original.inputs(), &initial_use.inputs())
        .unwrap();
    for format in ["Q8_0", "Q4_K_M", "Q5_K_M"] {
        let current_record = record(&bytes, &ids, adapters, first, format);
        let current_use = derivative_use(&current_record, &description);
        for mask in 1..8 {
            if format == "Q8_0" && mask == 7 {
                let mut same = shared
                    .prepare_quantized(
                        &registry,
                        &description,
                        &original.inputs(),
                        &current_use.inputs(),
                        &current_record,
                        profile(mask),
                    )
                    .unwrap();
                same.recheck_identity(&original.inputs(), &current_use.inputs(), &expected)
                    .unwrap();
            } else {
                reject_valid_other(
                    &shared,
                    &registry,
                    &description,
                    &original,
                    &current_use,
                    &current_record,
                    mask,
                    &expected,
                );
            }
        }
    }
    let changed_record = record(&bytes, &ids, adapters, other, "Q8_0");
    let changed_use = derivative_use(&changed_record, &description);
    reject_valid_other(
        &shared,
        &registry,
        &description,
        &original,
        &changed_use,
        &changed_record,
        7,
        &expected,
    );
    drop(initial);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[test]
fn quantized_identity_covers_both_grants_source_and_adapter() {
    let (mut cache, ids, description, manifest, adapters) = fixture();
    let derivative = cache.put("gguf", b"synthetic q8 model!");
    let bytes = sign_manifest(manifest.clone());
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, 8192, 65536).unwrap();
    let original = signed_use(&bytes, &description);
    let base_record = record(&bytes, &ids, adapters, derivative, "Q5_K_M");
    let derived = derivative_use(&base_record, &description);
    let mut prepared = shared
        .prepare_quantized(
            &registry,
            &description,
            &original.inputs(),
            &derived.inputs(),
            &base_record,
            profile(7),
        )
        .unwrap();
    let expected = prepared
        .execution_identity(&original.inputs(), &derived.inputs())
        .unwrap();

    for field in ["grant_id", "evidence_sha256"] {
        let mut changed = derivative_use(&base_record, &description);
        let mut value: serde_json::Value = serde_json::from_slice(&changed.grant).unwrap();
        value[field] = json!("f".repeat(64));
        changed.grant = serde_json::to_vec(&value).unwrap();
        changed.resign();
        reject_valid_other(
            &shared,
            &registry,
            &description,
            &original,
            &changed,
            &base_record,
            7,
            &expected,
        );
    }
    for field in ["grant_id", "evidence_sha256"] {
        let mut changed_original = signed_use(&bytes, &description);
        let mut grant: serde_json::Value = serde_json::from_slice(&changed_original.grant).unwrap();
        grant[field] = json!("f".repeat(64));
        changed_original.grant = serde_json::to_vec(&grant).unwrap();
        changed_original.resign();
        reject_valid_other(
            &shared,
            &registry,
            &description,
            &changed_original,
            &derived,
            &base_record,
            7,
            &expected,
        );
    }
    let mut changed_original = signed_use(&bytes, &description);
    let mut changed_derived = derivative_use(&base_record, &description);
    for signed in [&mut changed_original, &mut changed_derived] {
        let mut grant: serde_json::Value = serde_json::from_slice(&signed.grant).unwrap();
        let mut status: serde_json::Value = serde_json::from_slice(&signed.status).unwrap();
        grant["installation_sha256"] = json!("c".repeat(64));
        status["installation_sha256"] = json!("c".repeat(64));
        signed.grant = serde_json::to_vec(&grant).unwrap();
        signed.status = serde_json::to_vec(&status).unwrap();
        signed.context.installation_digest = ModelDigest::parse(&"c".repeat(64)).unwrap();
        signed.resign();
    }
    reject_valid_other(
        &shared,
        &registry,
        &description,
        &changed_original,
        &changed_derived,
        &base_record,
        7,
        &expected,
    );

    let alternate = cache.put("gguf", b"synthetic alternate base");
    let mut different_manifest = manifest.clone();
    let item = different_manifest["files"]
        .as_array_mut()
        .unwrap()
        .iter_mut()
        .find(|f| f["path"] == "base/base-f16.gguf")
        .unwrap();
    item["sha256"] = json!(alternate.to_hex());
    item["size"] = json!(b"synthetic alternate base".len());
    let different_bytes = sign_manifest(different_manifest);
    let different_selected =
        ManifestSelection::from_authenticated_manifest(&different_bytes, &KEY, &description, "und")
            .unwrap();
    let different_shared =
        SharedSelection::from_selection(&different_selected, &different_bytes).unwrap();
    let different_original = signed_use(&different_bytes, &description);
    let mut different_record = lineage(&different_bytes, &ids, adapters, derivative);
    different_record["original_base"] =
        json!({"sha256":alternate.to_hex(),"size":b"synthetic alternate base".len()});
    different_record["format"] = json!("Q5_K_M");
    let different_record = serde_json::to_vec(&different_record).unwrap();
    let different_use = derivative_use(&different_record, &description);
    reject_valid_other(
        &different_shared,
        &registry,
        &description,
        &different_original,
        &different_use,
        &different_record,
        7,
        &expected,
    );

    let alternate_adapter = cache.put("gguf", b"synthetic alternate adapter");
    let mut adapter_manifest = manifest;
    let item = adapter_manifest["files"]
        .as_array_mut()
        .unwrap()
        .iter_mut()
        .find(|f| f["path"] == "providers/833_step650/adapter-f16.gguf")
        .unwrap();
    item["sha256"] = json!(alternate_adapter.to_hex());
    item["size"] = json!(b"synthetic alternate adapter".len());
    let adapter_bytes = sign_manifest(adapter_manifest);
    let adapter_selected =
        ManifestSelection::from_authenticated_manifest(&adapter_bytes, &KEY, &description, "und")
            .unwrap();
    let adapter_shared =
        SharedSelection::from_selection(&adapter_selected, &adapter_bytes).unwrap();
    let adapter_original = signed_use(&adapter_bytes, &description);
    let mut adapter_record = lineage(&adapter_bytes, &ids, adapters, derivative);
    adapter_record["adapter_833"] =
        json!({"sha256":alternate_adapter.to_hex(),"size":b"synthetic alternate adapter".len()});
    adapter_record["format"] = json!("Q5_K_M");
    let adapter_record = serde_json::to_vec(&adapter_record).unwrap();
    let adapter_use = derivative_use(&adapter_record, &description);
    reject_valid_other(
        &adapter_shared,
        &registry,
        &description,
        &adapter_original,
        &adapter_use,
        &adapter_record,
        7,
        &expected,
    );
    drop(prepared);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[test]
fn quantized_identity_requires_current_pair_and_invalidates_failure_and_unwind() {
    let (mut cache, ids, description, manifest, adapters) = fixture();
    let derivative = cache.put("gguf", b"synthetic q8 model!");
    let bytes = sign_manifest(manifest);
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, 8192, 65536).unwrap();
    let mut original = signed_use(&bytes, &description);
    let record = record(&bytes, &ids, adapters, derivative, "Q8_0");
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
    let identity = prepared
        .execution_identity(&original.inputs(), &derived.inputs())
        .unwrap();
    original.replace_status(6, false);
    assert!(
        prepared
            .recheck_identity(&original.inputs(), &derived.inputs(), &identity)
            .is_err()
    );
    assert!(prepared.checked().is_err());
    derived.replace_status(6, false);
    prepared
        .recheck_identity(&original.inputs(), &derived.inputs(), &identity)
        .unwrap();
    for revoked in ["a", "b"] {
        set_revoked(&mut original, &mut derived, revoked);
        assert!(
            prepared
                .recheck_identity(&original.inputs(), &derived.inputs(), &identity)
                .is_err()
        );
        assert!(prepared.checked().is_err());
        original.replace_status(6, false);
        derived.replace_status(6, false);
        prepared
            .recheck_identity(&original.inputs(), &derived.inputs(), &identity)
            .unwrap();
    }
    let mut invalid = derived.inputs();
    invalid.grant_signature = &[0; 64];
    assert!(
        prepared
            .recheck_identity(&original.inputs(), &invalid, &identity)
            .is_err()
    );
    assert!(prepared.checked().is_err());
    test_panic_during_identity();
    let caught = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
        let _ = prepared.execution_identity(&original.inputs(), &derived.inputs());
    }));
    assert!(caught.is_err());
    assert!(prepared.checked().is_err());
    prepared
        .recheck_identity(&original.inputs(), &derived.inputs(), &identity)
        .unwrap();
    prepared.test_forge_retained_derivative(ids.base_encoder);
    assert!(
        prepared
            .execution_identity(&original.inputs(), &derived.inputs())
            .is_err()
    );
    assert!(prepared.checked().is_err());
    drop(prepared);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    for case in 1..=4 {
        let mut candidate = shared
            .prepare_quantized(
                &registry,
                &description,
                &original.inputs(),
                &derived.inputs(),
                &record,
                profile(7),
            )
            .unwrap();
        let own = candidate
            .execution_identity(&original.inputs(), &derived.inputs())
            .unwrap();
        candidate.test_forge_retained_shape(case, ids.base_encoder);
        assert!(
            candidate
                .recheck_identity(&original.inputs(), &derived.inputs(), &own)
                .is_err()
        );
        assert!(candidate.checked().is_err());
        drop(candidate);
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[test]
#[allow(unsafe_code)]
fn quantized_identity_rejects_inherited_process() {
    unsafe extern "C" {
        fn fork() -> i32;
        fn waitpid(pid: i32, status: *mut i32, options: i32) -> i32;
        fn kill(pid: i32, signal: i32) -> i32;
        fn _exit(status: i32) -> !;
    }
    let (mut cache, ids, description, manifest, adapters) = fixture();
    let derivative = cache.put("gguf", b"synthetic q8 model!");
    let bytes = sign_manifest(manifest);
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, 8192, 65536).unwrap();
    let original = signed_use(&bytes, &description);
    let record = record(&bytes, &ids, adapters, derivative, "Q8_0");
    let derived = derivative_use(&record, &description);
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
    let identity = prepared
        .execution_identity(&original.inputs(), &derived.inputs())
        .unwrap();
    let child = unsafe { fork() };
    assert!(child >= 0);
    if child == 0 {
        let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
            let inherited_denied = prepared
                .recheck_identity(&original.inputs(), &derived.inputs(), &identity)
                .is_err();
            // A fresh child-owned candidate must also reject the parent's identity.
            // No inherited quota lock or destructor is used in the child.
            let child_registry =
                SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, 8192, 65536)?;
            let mut fresh = shared.prepare_quantized(
                &child_registry,
                &description,
                &original.inputs(),
                &derived.inputs(),
                &record,
                profile(7),
            )?;
            let foreign_denied = fresh
                .recheck_identity(&original.inputs(), &derived.inputs(), &identity)
                .is_err()
                && fresh.checked().is_err();
            std::mem::forget(fresh);
            std::mem::forget(child_registry);
            Ok::<bool, RegistryError>(inherited_denied && foreign_denied)
        }));
        unsafe { _exit(if matches!(result, Ok(Ok(true))) { 0 } else { 1 }) }
    }
    let mut status = 0;
    let deadline = std::time::Instant::now() + std::time::Duration::from_secs(10);
    loop {
        let waited = unsafe { waitpid(child, &mut status, 1) }; // WNOHANG
        if waited == child {
            break;
        }
        assert_eq!(waited, 0);
        if std::time::Instant::now() >= deadline {
            unsafe {
                kill(child, 9);
                waitpid(child, &mut status, 0);
            }
            panic!("fork identity test timed out");
        }
        std::thread::sleep(std::time::Duration::from_millis(10));
    }
    assert_eq!(status, 0);
    prepared
        .recheck_identity(&original.inputs(), &derived.inputs(), &identity)
        .unwrap();
    drop(prepared);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}
