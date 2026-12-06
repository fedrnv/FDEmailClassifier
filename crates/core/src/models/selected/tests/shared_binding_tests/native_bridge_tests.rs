use super::*;
use crate::inference::{Configuration, Control, Device, GuardPurpose, InferenceError};
use crate::models::selected::manifest::shared::SharedOpenError;
use std::time::{Duration, Instant};

const MAX_FILE: usize = 32 * 1024 * 1024;
const BUDGET: usize = 64 * 1024 * 1024;
const INPUT: &str =
    r#"{"body":"alpha beta gamma delta epsilon zeta eta theta","subject":"fixture"}"#;

fn control() -> Control {
    Control::new(Instant::now() + Duration::from_secs(180))
}

fn technical(variable: &str, expected: &str) -> Vec<u8> {
    let path = std::env::var_os(variable).expect("technical fixture path");
    let bytes = fs::read(path).expect("technical fixture bytes");
    assert_eq!(format!("{:x}", Sha256::digest(&bytes)), expected);
    bytes
}

pub(super) fn technical_fixture(bad_second: bool) -> (Cache, Vec<u8>, Vec<u8>) {
    let (mut cache, _, description, mut manifest, _) = fixture();
    let base = technical(
        "FDEC_TEST_GGUF",
        "734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6",
    );
    let first = technical(
        "FDEC_TEST_LORA_833",
        "17cf25ee018168a3db7ea4b8d0fb0db45963840a901e9f59037beb03b51234c3",
    );
    let second = if bad_second {
        b"invalid technical adapter".to_vec()
    } else {
        technical(
            "FDEC_TEST_LORA_1234",
            "ef3ce71273e3c9e45ebcdb778a6bd6fd2dfc1f2e403fabe9481dbe3bdf088f45",
        )
    };
    for (path, data) in [
        ("base/base-f16.gguf", &base),
        ("providers/833_step650/adapter-f16.gguf", &first),
        ("providers/1234_step960/adapter-f16.gguf", &second),
    ] {
        let digest = cache.put("gguf", data);
        let entry = manifest["files"]
            .as_array_mut()
            .unwrap()
            .iter_mut()
            .find(|entry| entry["path"] == path)
            .unwrap();
        entry["sha256"] = json!(digest.to_hex());
        entry["size"] = json!(data.len());
    }
    (cache, description, sign_manifest(manifest))
}

#[test]
#[ignore = "requires random technical GGUF and two nonzero technical adapters"]
fn verified_native_bridge_opens_all_profiles_and_retains_budget() {
    let (cache, description, bytes) = technical_fixture(false);
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let signed = signed_use(&bytes, &description);
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, MAX_FILE, BUDGET).unwrap();
    let guard = control();
    for mask in 1..8 {
        let mut prepared = shared
            .prepare(&registry, &description, &signed.inputs(), profile(mask))
            .unwrap();
        let before = registry.budget_status().unwrap().used_bytes;
        let mut group = prepared
            .open_native(&signed.inputs(), Configuration::default(), &guard)
            .unwrap();
        assert_eq!(
            group.test_role_mask().unwrap(),
            [mask & 1 != 0, mask & 2 != 0, mask & 4 != 0]
        );
        assert_eq!(registry.budget_status().unwrap().used_bytes, before);
        let mut features = Vec::new();
        for role in 0..3 {
            if mask & (1 << role) == 0 {
                continue;
            }
            if role < 2 {
                assert_eq!(
                    group.test_guard(role, INPUT, GuardPurpose::EvaluatedGeneral),
                    Err(InferenceError::BackendUnavailable)
                );
                assert_eq!(
                    group.test_guard(role, INPUT, GuardPurpose::SelectedSecurity),
                    Err(InferenceError::BackendUnavailable)
                );
            }
            let a = group.test_features(role, INPUT, &guard).unwrap();
            assert!(!a.is_empty() && a.iter().all(|value| value.is_finite()));
            assert_eq!(a, group.test_features(role, INPUT, &guard).unwrap());
            features.push(a);
        }
        if mask == 7 {
            let difference = |a: &[f32], b: &[f32]| {
                a.iter()
                    .zip(b)
                    .map(|(x, y)| (x - y).abs())
                    .fold(0.0f32, f32::max)
            };
            assert!(difference(&features[0], &features[1]) > 1e-6);
            assert!(difference(&features[0], &features[2]) > 1e-6);
        }
        drop(group);
        assert_eq!(registry.budget_status().unwrap().used_bytes, before);
        drop(prepared);
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
        #[cfg(feature = "synthetic-fixtures")]
        assert_eq!(crate::inference::test_shared_live_counts(), [0, 0, 0, 0]);
    }
}

#[test]
#[ignore = "requires random technical GGUF and two nonzero technical adapters"]
fn verified_native_bridge_rejects_bad_authority_cancellation_and_device() {
    let (cache, description, bytes) = technical_fixture(false);
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let signed = signed_use(&bytes, &description);
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, MAX_FILE, BUDGET).unwrap();
    let mut prepared = shared
        .prepare(&registry, &description, &signed.inputs(), profile(3))
        .unwrap();
    let before = registry.budget_status().unwrap().used_bytes;
    let mut revoked = signed_use(&bytes, &description);
    revoked.replace_status(6, true);
    assert!(matches!(
        prepared.open_native(&revoked.inputs(), Configuration::default(), &control()),
        Err(SharedOpenError::Verification(_))
    ));
    assert!(prepared.checked().is_err());
    let mut expired = signed_use(&bytes, &description);
    expired.context.now_utc_seconds = 190;
    assert!(matches!(
        prepared.open_native(&expired.inputs(), Configuration::default(), &control()),
        Err(SharedOpenError::Verification(_))
    ));
    let cancelled = control();
    cancelled.cancel();
    assert!(matches!(
        prepared.open_native(&signed.inputs(), Configuration::default(), &cancelled),
        Err(SharedOpenError::Native(InferenceError::Cancelled))
    ));
    let gpu = Configuration {
        device: Device::Gpu,
        ..Configuration::default()
    };
    assert!(matches!(
        prepared.open_native(&signed.inputs(), gpu, &control()),
        Err(SharedOpenError::Native(InferenceError::UnsupportedDevice))
    ));
    #[cfg(feature = "synthetic-fixtures")]
    {
        // Deterministic test-only checkpoints exercise cancellation after a
        // native base exists and after the post-open signature recheck.
        let during_open = control();
        crate::inference::test_cancel_after_shared_base();
        assert!(matches!(
            prepared.open_native(&signed.inputs(), Configuration::default(), &during_open),
            Err(SharedOpenError::Native(InferenceError::Cancelled))
        ));
        assert!(during_open.is_cancelled());
        assert_eq!(crate::inference::test_shared_live_counts(), [0, 0, 0, 0]);
        let after_recheck = control();
        crate::models::selected::manifest::shared::test_cancel_after_recheck();
        assert!(matches!(
            prepared.open_native(&signed.inputs(), Configuration::default(), &after_recheck),
            Err(SharedOpenError::Native(InferenceError::Cancelled))
        ));
        assert!(after_recheck.is_cancelled());
        assert_eq!(crate::inference::test_shared_live_counts(), [0, 0, 0, 0]);
    }
    assert_eq!(registry.budget_status().unwrap().used_bytes, before);
    #[cfg(feature = "synthetic-fixtures")]
    assert_eq!(crate::inference::test_shared_live_counts(), [0, 0, 0, 0]);
    drop(prepared);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[test]
#[ignore = "requires random technical GGUF and a nonzero technical adapter"]
fn verified_native_bridge_partial_open_failure_releases_native_resources() {
    let (cache, description, bytes) = technical_fixture(true);
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let signed = signed_use(&bytes, &description);
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, MAX_FILE, BUDGET).unwrap();
    let mut prepared = shared
        .prepare(&registry, &description, &signed.inputs(), profile(3))
        .unwrap();
    let before = registry.budget_status().unwrap().used_bytes;
    assert!(matches!(
        prepared.open_native(&signed.inputs(), Configuration::default(), &control()),
        Err(SharedOpenError::Native(InferenceError::InvalidModel))
    ));
    #[cfg(feature = "synthetic-fixtures")]
    assert_eq!(crate::inference::test_shared_live_counts(), [0, 0, 0, 0]);
    assert_eq!(registry.budget_status().unwrap().used_bytes, before);
    drop(prepared);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[test]
#[allow(unsafe_code)]
#[ignore = "requires random technical GGUF and a nonzero technical adapter"]
fn verified_native_bridge_denies_preexisting_group_in_forked_child() {
    unsafe extern "C" {
        fn fork() -> i32;
        fn waitpid(pid: i32, status: *mut i32, options: i32) -> i32;
        fn _exit(status: i32) -> !;
    }
    let (cache, description, bytes) = technical_fixture(false);
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let signed = signed_use(&bytes, &description);
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, MAX_FILE, BUDGET).unwrap();
    let mut prepared = shared
        .prepare(&registry, &description, &signed.inputs(), profile(1))
        .unwrap();
    let group = prepared
        .open_native(&signed.inputs(), Configuration::default(), &control())
        .unwrap();
    assert_eq!(group.test_role_mask().unwrap(), [true, false, false]);
    let child = unsafe { fork() };
    assert!(child >= 0);
    if child == 0 {
        let denied = group.test_role_mask().is_err();
        drop(group);
        unsafe { _exit(if denied { 0 } else { 1 }) }
    }
    let mut status = 0;
    assert_eq!(unsafe { waitpid(child, &mut status, 0) }, child);
    assert_eq!(status, 0);
    assert_eq!(group.test_role_mask().unwrap(), [true, false, false]);
    drop(group);
    drop(prepared);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}
