use super::*;
use crate::models::selected::manifest::{ManifestSelection, shared::SharedSelection};
use crate::runtime::selected::SelectedModelProfile;
use hmac::{Hmac, Mac};

#[cfg(feature = "llama-cpp-shared-lora")]
mod native_bridge_tests;

#[cfg(feature = "llama-cpp-shared-lora")]
mod quantized_native_tests;

mod quantized_identity_tests;
mod quantized_tests;

const KEY: [u8; 32] = [7; 32];

fn sign_manifest(mut value: serde_json::Value) -> Vec<u8> {
    value.as_object_mut().unwrap().remove("hmac_sha256");
    let mut mac = Hmac::<Sha256>::new_from_slice(&KEY).unwrap();
    mac.update(b"fdec-model-candidate/v1\0");
    mac.update(&serde_json::to_vec(&value).unwrap());
    value["hmac_sha256"] = json!(format!("{:x}", mac.finalize().into_bytes()));
    serde_json::to_vec(&value).unwrap()
}

fn fixture() -> (
    Cache,
    SelectedIdentities,
    Vec<u8>,
    serde_json::Value,
    [ModelDigest; 2],
) {
    let mut cache = Cache::new();
    let ids = cache.fixture(42);
    let description = serde_json::to_vec(&selection_description(&ids)).unwrap();
    let a = cache.put("gguf", b"synthetic adapter A");
    let b = cache.put("gguf", b"synthetic adapter B longer");
    let mut manifest = manifest_fixture(&cache, &ids, &description);
    let files = manifest["files"].as_array_mut().unwrap();
    for (path, digest) in [
        ("providers/833_step650/adapter-f16.gguf", a),
        ("providers/1234_step960/adapter-f16.gguf", b),
    ] {
        let size = fs::metadata(cache.root.join(format!("{}.gguf", digest.to_hex())))
            .unwrap()
            .len();
        files.push(json!({"path":path,"sha256":digest.to_hex(),"size":size}));
    }
    (cache, ids, description, manifest, [a, b])
}

fn signed_use(manifest: &[u8], description: &[u8]) -> SyntheticUse {
    let mut use_doc = SyntheticUse::new(manifest, description, false);
    use_doc.set_languages(json!(["und"]));
    use_doc
}

fn profile(mask: u8) -> SelectedModelProfile {
    SelectedModelProfile::new(mask & 1 != 0, mask & 2 != 0, mask & 4 != 0).unwrap()
}

#[test]
fn shared_binding_profiles_retain_exact_sealed_components_and_budget() {
    let (cache, ids, description, manifest, adapters) = fixture();
    let bytes = sign_manifest(manifest);
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let signed = signed_use(&bytes, &description);
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, 8192, 65536).unwrap();
    let base_charge = {
        let prepared = shared
            .prepare(&registry, &description, &signed.inputs(), profile(4))
            .unwrap();
        let checked = prepared.checked().unwrap();
        assert!(checked.base().unwrap().0 == ids.base_encoder);
        assert_eq!(checked.base().unwrap().1, 2);
        assert_eq!(checked.adapter_scale().unwrap(), 1.0);
        assert!(
            checked.adapter_833().unwrap().is_none() && checked.adapter_1234().unwrap().is_none()
        );
        registry.budget_status().unwrap().used_bytes
    };
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    for mask in 1..8 {
        let mut prepared = shared
            .prepare(&registry, &description, &signed.inputs(), profile(mask))
            .unwrap();
        let checked = prepared.checked().unwrap();
        assert_eq!(checked.profile().unwrap(), profile(mask));
        let (digest, size) = checked.base().unwrap();
        assert!(digest == ids.base_encoder);
        let base = checked.test_snapshot(0).unwrap().unwrap();
        assert_eq!(fs::read(base.path()).unwrap(), b"c*");
        assert_eq!(size, 2);
        let mut expected = base_charge;
        for (index, item) in [
            checked.adapter_833().unwrap(),
            checked.adapter_1234().unwrap(),
        ]
        .into_iter()
        .enumerate()
        {
            assert_eq!(item.is_some(), mask & (1 << index) != 0);
            if let Some((digest, size)) = item {
                assert!(digest == adapters[index]);
                let snapshot = checked.test_snapshot(index + 1).unwrap().unwrap();
                let expected_bytes = if index == 0 {
                    b"synthetic adapter A".as_slice()
                } else {
                    b"synthetic adapter B longer".as_slice()
                };
                assert_eq!(fs::read(snapshot.path()).unwrap(), expected_bytes);
                assert_eq!(size, expected_bytes.len() as u64);
                expected += expected_bytes.len();
                let mut writer = fs::OpenOptions::new()
                    .write(true)
                    .open(snapshot.path())
                    .unwrap();
                assert!(std::io::Write::write_all(&mut writer, b"x").is_err());
            }
        }
        assert_eq!(registry.budget_status().unwrap().used_bytes, expected);
        prepared.recheck(&signed.inputs()).unwrap();
        drop(prepared);
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[test]
fn shared_binding_rejects_manifest_and_component_tampering() {
    let (mut cache, ids, description, manifest, adapters) = fixture();
    let bytes = sign_manifest(manifest.clone());
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let mut changed = bytes.clone();
    changed.push(b' ');
    assert!(SharedSelection::from_selection(&selected, &changed).is_err());
    assert!(
        ManifestSelection::from_authenticated_manifest(&changed, &[8; 32], &description, "und")
            .is_err()
    );
    let mut missing = manifest.clone();
    missing["files"].as_array_mut().unwrap().pop();
    let missing = sign_manifest(missing);
    let missing_selected =
        ManifestSelection::from_authenticated_manifest(&missing, &KEY, &description, "und")
            .unwrap();
    assert!(SharedSelection::from_selection(&missing_selected, &missing).is_err());
    let mut duplicate = manifest.clone();
    let last = duplicate["files"]
        .as_array()
        .unwrap()
        .last()
        .unwrap()
        .clone();
    duplicate["files"].as_array_mut().unwrap().push(last);
    assert!(
        ManifestSelection::from_authenticated_manifest(
            &sign_manifest(duplicate),
            &KEY,
            &description,
            "und"
        )
        .is_err()
    );
    let mut malformed = manifest.clone();
    malformed["files"]
        .as_array_mut()
        .unwrap()
        .last_mut()
        .unwrap()["sha256"] = json!("bad");
    assert!(
        ManifestSelection::from_authenticated_manifest(
            &sign_manifest(malformed),
            &KEY,
            &description,
            "und"
        )
        .is_err()
    );
    let mut alias = manifest.clone();
    alias["files"].as_array_mut().unwrap().last_mut().unwrap()["sha256"] =
        json!(ids.base_encoder.to_hex());
    let alias = sign_manifest(alias);
    let alias_selected =
        ManifestSelection::from_authenticated_manifest(&alias, &KEY, &description, "und").unwrap();
    assert!(SharedSelection::from_selection(&alias_selected, &alias).is_err());
    let mut wrong_size = manifest.clone();
    wrong_size["files"]
        .as_array_mut()
        .unwrap()
        .last_mut()
        .unwrap()["size"] = json!(1);
    let wrong_size = sign_manifest(wrong_size);
    let wrong_selected =
        ManifestSelection::from_authenticated_manifest(&wrong_size, &KEY, &description, "und")
            .unwrap();
    let wrong_shared = SharedSelection::from_selection(&wrong_selected, &wrong_size).unwrap();
    let signed = signed_use(&wrong_size, &description);
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, 8192, 65536).unwrap();
    assert!(
        wrong_shared
            .prepare(&registry, &description, &signed.inputs(), profile(3))
            .is_err()
    );
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let signed = signed_use(&bytes, &description);
    let path_a = cache.root.join(format!("{}.gguf", adapters[0].to_hex()));
    let path_b = cache.root.join(format!("{}.gguf", adapters[1].to_hex()));
    let original_a = fs::read(&path_a).unwrap();
    let original_b = fs::read(&path_b).unwrap();
    fs::write(&path_a, &original_b).unwrap();
    fs::write(&path_b, &original_a).unwrap();
    assert!(
        shared
            .prepare(&registry, &description, &signed.inputs(), profile(3))
            .is_err()
    );
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    fs::write(&path_a, original_a).unwrap();
    fs::write(&path_b, original_b).unwrap();
    let parked = cache.root.join("temporarily-unavailable-adapter.gguf");
    fs::rename(&path_a, &parked).unwrap();
    assert!(
        shared
            .prepare(&registry, &description, &signed.inputs(), profile(1))
            .is_err()
    );
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    // An unselected adapter does not need to be retained or opened.
    let base_only = shared
        .prepare(&registry, &description, &signed.inputs(), profile(4))
        .unwrap();
    assert!(
        base_only
            .checked()
            .unwrap()
            .adapter_833()
            .unwrap()
            .is_none()
    );
    drop(base_only);
    fs::rename(&parked, &path_a).unwrap();
    let other = cache.put("gguf", b"another fixture");
    assert!(other != adapters[0]);
}

#[test]
fn shared_binding_rechecks_clear_old_observation_and_fail_closed() {
    let (cache, _, description, mut manifest, _) = fixture();
    let bytes = sign_manifest(manifest.clone());
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let signed = signed_use(&bytes, &description);
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, 8192, 65536).unwrap();
    let mut prepared = shared
        .prepare(&registry, &description, &signed.inputs(), profile(3))
        .unwrap();
    let mut revoked = signed_use(&bytes, &description);
    revoked.replace_status(6, true);
    assert!(prepared.recheck(&revoked.inputs()).is_err());
    assert!(prepared.checked().is_err());
    prepared.recheck(&signed.inputs()).unwrap();
    assert!(prepared.checked().is_ok());
    let mut wrong_language = signed_use(&bytes, &description);
    wrong_language.set_languages(json!(["en"]));
    assert!(prepared.recheck(&wrong_language.inputs()).is_err());
    assert!(prepared.checked().is_err());
    let mut wrong_issuer = signed_use(&bytes, &description);
    wrong_issuer.public_key = [0; 32];
    assert!(prepared.recheck(&wrong_issuer.inputs()).is_err());
    assert!(prepared.checked().is_err());
    manifest["context"]["fixture_id"] = json!("independent-candidate");
    let other_bytes = sign_manifest(manifest);
    let other = signed_use(&other_bytes, &description);
    let other_selected =
        ManifestSelection::from_authenticated_manifest(&other_bytes, &KEY, &description, "und")
            .unwrap();
    let other_shared = SharedSelection::from_selection(&other_selected, &other_bytes).unwrap();
    let mut other_prepared = other_shared
        .prepare(&registry, &description, &other.inputs(), profile(3))
        .unwrap();
    other_prepared.recheck(&other.inputs()).unwrap();
    assert!(other.inputs().verify_language("und").is_ok());
    assert!(prepared.recheck(&other.inputs()).is_err());
    assert!(prepared.checked().is_err());
    assert!(other_prepared.recheck(&signed.inputs()).is_err());
    assert!(other_prepared.checked().is_err());
    prepared.recheck(&signed.inputs()).unwrap();
    let mut fresh = signed_use(&bytes, &description);
    fresh.replace_status(6, false);
    prepared.recheck(&fresh.inputs()).unwrap();
    let mut changed_grant = signed_use(&bytes, &description);
    let mut grant: serde_json::Value = serde_json::from_slice(&changed_grant.grant).unwrap();
    grant["evidence_sha256"] = json!("f".repeat(64));
    changed_grant.grant = serde_json::to_vec(&grant).unwrap();
    changed_grant.resign();
    assert!(changed_grant.inputs().verify_language("und").is_ok());
    assert!(prepared.recheck(&changed_grant.inputs()).is_err());
    assert!(prepared.checked().is_err());
    prepared.recheck(&signed.inputs()).unwrap();
}

#[test]
fn shared_binding_sealed_leases_survive_source_changes_and_last_owner_drop() {
    let (cache, _, description, manifest, adapters) = fixture();
    let bytes = sign_manifest(manifest);
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let signed = signed_use(&bytes, &description);
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, 8192, 65536).unwrap();
    let mut prepared = shared
        .prepare(&registry, &description, &signed.inputs(), profile(1))
        .unwrap();
    let checked = prepared.checked().unwrap();
    let adapter = checked.test_snapshot(1).unwrap().unwrap();
    let path = adapter.path().to_owned();
    let lease = Arc::clone(&adapter._lease);
    fs::write(
        cache.root.join(format!("{}.gguf", adapters[0].to_hex())),
        b"changed after preparation",
    )
    .unwrap();
    prepared.recheck(&signed.inputs()).unwrap();
    assert_eq!(fs::read(&path).unwrap(), b"synthetic adapter A");
    drop(prepared);
    assert_eq!(fs::read(&path).unwrap(), b"synthetic adapter A");
    assert_eq!(
        registry.budget_status().unwrap().used_bytes,
        b"synthetic adapter A".len()
    );
    drop(lease);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    assert!(fs::read(path).is_err());
    assert!(
        shared
            .prepare(&registry, &description, &signed.inputs(), profile(1))
            .is_err()
    );
}

#[test]
#[allow(unsafe_code)]
fn shared_binding_forked_child_cannot_reuse_or_drop_inherited_locks() {
    unsafe extern "C" {
        fn fork() -> i32;
        fn waitpid(pid: i32, status: *mut i32, options: i32) -> i32;
        fn _exit(status: i32) -> !;
    }
    let (cache, _, description, manifest, _) = fixture();
    let bytes = sign_manifest(manifest);
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let signed = signed_use(&bytes, &description);
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, 8192, 65536).unwrap();
    let prepared = shared
        .prepare(&registry, &description, &signed.inputs(), profile(1))
        .unwrap();
    let before_fork = prepared.checked().unwrap();
    // The child only checks the PID, drops the inherited wrapper and exits;
    // it does not touch the registry mutex or perform inference.
    let pid = unsafe { fork() };
    assert!(pid >= 0);
    if pid == 0 {
        let denied = prepared.checked().is_err()
            && before_fork.profile().is_err()
            && before_fork.base().is_err()
            && before_fork.adapter_833().is_err()
            && before_fork.adapter_1234().is_err()
            && before_fork.adapter_scale().is_err()
            && before_fork.test_snapshot(1).is_err();
        drop(prepared);
        unsafe { _exit(if denied { 0 } else { 1 }) }
    }
    let mut status = 0;
    assert_eq!(unsafe { waitpid(pid, &mut status, 0) }, pid);
    assert_eq!(status, 0);
    assert!(prepared.checked().is_ok());
    drop(prepared);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[test]
fn shared_binding_budget_failure_rolls_back_and_requires_sealed_registry() {
    let (cache, _, description, manifest, _) = fixture();
    let bytes = sign_manifest(manifest);
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let signed = signed_use(&bytes, &description);
    let probe =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, 8192, 65536).unwrap();
    let base = shared
        .prepare(&probe, &description, &signed.inputs(), profile(4))
        .unwrap();
    let baseline = probe.budget_status().unwrap().used_bytes;
    drop(base);
    assert!(baseline > 8192);
    let limited = SelectedRegistry::with_shared_linux_model_snapshots(
        &cache.root,
        8192,
        baseline + b"synthetic adapter A".len(),
    )
    .unwrap();
    assert!(matches!(
        shared.prepare(&limited, &description, &signed.inputs(), profile(3)),
        Err(RegistryError::BudgetExceeded)
    ));
    assert_eq!(limited.budget_status().unwrap().used_bytes, 0);
    let legacy = SelectedRegistry::with_budget(&cache.root, 8192, 65536).unwrap();
    assert!(matches!(
        shared.prepare(&legacy, &description, &signed.inputs(), profile(4)),
        Err(RegistryError::InvalidConfiguration)
    ));
    assert_eq!(legacy.budget_status().unwrap().used_bytes, 0);
}
