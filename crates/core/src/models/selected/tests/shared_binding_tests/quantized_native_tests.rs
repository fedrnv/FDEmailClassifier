use super::native_bridge_tests::technical_fixture;
use super::quantized_tests::{derivative_use, set_revoked};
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

fn fixture_q8(bad_second: bool) -> (Cache, Vec<u8>, Vec<u8>, Vec<u8>) {
    let (mut cache, description, manifest) = technical_fixture(bad_second);
    let q8 = fs::read(std::env::var_os("FDEC_TEST_Q8").expect("technical Q8 path")).unwrap();
    assert_eq!(
        format!("{:x}", Sha256::digest(&q8)),
        "fef9f0a2b865716c7de99bd0b9742cbfebaf0339a57b9974fc5dff91596ae330"
    );
    let size = q8.len();
    let digest = cache.put("gguf", &q8);
    let document: serde_json::Value = serde_json::from_slice(&manifest).unwrap();
    let file = |path: &str| {
        let value = document["files"]
            .as_array()
            .unwrap()
            .iter()
            .find(|f| f["path"] == path)
            .unwrap();
        json!({"sha256":value["sha256"],"size":value["size"]})
    };
    let record = json!({
        "schema":"fdec-quantized-shared-lineage/v1",
        "original_manifest_sha256":format!("{:x}", Sha256::digest(&manifest)),
        "original_base":file("base/base-f16.gguf"),
        "derivative":{"sha256":digest.to_hex(),"size":size},
        "format":"Q8_0",
        "adapter_833":file("providers/833_step650/adapter-f16.gguf"),
        "adapter_1234":file("providers/1234_step960/adapter-f16.gguf"),
    });
    (
        cache,
        description,
        manifest,
        serde_json::to_vec(&record).unwrap(),
    )
}

#[test]
#[ignore = "requires hash-verified random technical Q8 GGUF and nonzero synthetic adapters"]
fn quantized_native_all_profiles_keep_role_isolation_and_scoped_guards() {
    let (cache, description, bytes, record) = fixture_q8(false);
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let original = signed_use(&bytes, &description);
    let derived = derivative_use(&record, &description);
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, MAX_FILE, BUDGET).unwrap();
    for mask in 1..8 {
        let mut prepared = shared
            .prepare_quantized(
                &registry,
                &description,
                &original.inputs(),
                &derived.inputs(),
                &record,
                profile(mask),
            )
            .unwrap();
        let before = registry.budget_status().unwrap().used_bytes;
        let mut session = prepared
            .open_native(
                &original.inputs(),
                &derived.inputs(),
                Configuration::default(),
                &control(),
            )
            .unwrap();
        assert_eq!(
            session.test_role_mask().unwrap(),
            [mask & 1 != 0, mask & 2 != 0, mask & 4 != 0]
        );
        assert_eq!(registry.budget_status().unwrap().used_bytes, before);
        let mut features = Vec::new();
        for role in 0..3 {
            if mask & (1 << role) == 0 {
                continue;
            }
            for purpose in [
                GuardPurpose::EvaluatedGeneral,
                GuardPurpose::SelectedSecurity,
            ] {
                let adapter = match role {
                    0 => Some("17cf25ee018168a3db7ea4b8d0fb0db45963840a901e9f59037beb03b51234c3"),
                    1 => Some("ef3ce71273e3c9e45ebcdb778a6bd6fd2dfc1f2e403fabe9481dbe3bdf088f45"),
                    _ => None,
                };
                let matching_purpose = (role < 2 && purpose == GuardPurpose::EvaluatedGeneral)
                    || (role == 2 && purpose == GuardPurpose::SelectedSecurity);
                let qualified = matching_purpose
                    && crate::inference::test_shared_tuple_guard(
                        "fef9f0a2b865716c7de99bd0b9742cbfebaf0339a57b9974fc5dff91596ae330",
                        adapter,
                        role as u8,
                    );
                let expected = if !qualified {
                    Err(InferenceError::BackendUnavailable)
                } else if role < 2 {
                    // This is a raw JSON input, not a fully wrapped general prompt.
                    Err(InferenceError::InvalidInput)
                } else {
                    Ok(())
                };
                assert_eq!(session.test_guard(role, INPUT, purpose), expected);
            }
            let a = session.test_features(role, INPUT, &control()).unwrap();
            assert!(!a.is_empty() && a.iter().all(|v| v.is_finite()));
            assert_eq!(a, session.test_features(role, INPUT, &control()).unwrap());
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
        drop(session);
        assert_eq!(registry.budget_status().unwrap().used_bytes, before);
        drop(prepared);
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
        #[cfg(feature = "synthetic-fixtures")]
        assert_eq!(crate::inference::test_shared_live_counts(), [0, 0, 0, 0]);
    }
}

#[test]
#[ignore = "requires hash-verified random technical Q8 GGUF and nonzero synthetic adapters"]
fn quantized_native_rejects_revocation_cancellation_and_bad_device() {
    let (cache, description, bytes, record) = fixture_q8(false);
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, MAX_FILE, BUDGET).unwrap();
    for id in ["a", "b"] {
        let mut original = signed_use(&bytes, &description);
        let mut derived = derivative_use(&record, &description);
        let mut prepared = shared
            .prepare_quantized(
                &registry,
                &description,
                &original.inputs(),
                &derived.inputs(),
                &record,
                profile(3),
            )
            .unwrap();
        let before = registry.budget_status().unwrap().used_bytes;
        set_revoked(&mut original, &mut derived, id);
        assert!(matches!(
            prepared.open_native(
                &original.inputs(),
                &derived.inputs(),
                Configuration::default(),
                &control()
            ),
            Err(SharedOpenError::Verification(_))
        ));
        assert!(prepared.checked().is_err());
        original = signed_use(&bytes, &description);
        derived = derivative_use(&record, &description);
        let mut wrong = derived.inputs();
        wrong.grant_signature = &[0; 64];
        assert!(matches!(
            prepared.open_native(
                &original.inputs(),
                &wrong,
                Configuration::default(),
                &control()
            ),
            Err(SharedOpenError::Verification(_))
        ));
        let cancelled = control();
        cancelled.cancel();
        assert!(matches!(
            prepared.open_native(
                &original.inputs(),
                &derived.inputs(),
                Configuration::default(),
                &cancelled
            ),
            Err(SharedOpenError::Native(InferenceError::Cancelled))
        ));
        let gpu = Configuration {
            device: Device::Gpu,
            ..Configuration::default()
        };
        assert!(matches!(
            prepared.open_native(&original.inputs(), &derived.inputs(), gpu, &control()),
            Err(SharedOpenError::Native(InferenceError::UnsupportedDevice))
        ));
        #[cfg(feature = "synthetic-fixtures")]
        {
            let during = control();
            crate::inference::test_cancel_after_shared_base();
            assert!(matches!(
                prepared.open_native(
                    &original.inputs(),
                    &derived.inputs(),
                    Configuration::default(),
                    &during
                ),
                Err(SharedOpenError::Native(InferenceError::Cancelled))
            ));
            assert!(during.is_cancelled());
            assert_eq!(crate::inference::test_shared_live_counts(), [0, 0, 0, 0]);
            let after = control();
            crate::models::selected::manifest::shared::quantized::test_cancel_after_recheck();
            assert!(matches!(
                prepared.open_native(
                    &original.inputs(),
                    &derived.inputs(),
                    Configuration::default(),
                    &after
                ),
                Err(SharedOpenError::Native(InferenceError::Cancelled))
            ));
            assert!(after.is_cancelled());
            assert_eq!(crate::inference::test_shared_live_counts(), [0, 0, 0, 0]);
        }
        assert_eq!(registry.budget_status().unwrap().used_bytes, before);
        drop(prepared);
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[test]
#[ignore = "requires hash-verified random technical Q8 GGUF and synthetic adapters"]
fn quantized_native_partial_open_failure_releases_resources() {
    let (cache, description, bytes, record) = fixture_q8(true);
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let original = signed_use(&bytes, &description);
    let derived = derivative_use(&record, &description);
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, MAX_FILE, BUDGET).unwrap();
    let mut prepared = shared
        .prepare_quantized(
            &registry,
            &description,
            &original.inputs(),
            &derived.inputs(),
            &record,
            profile(3),
        )
        .unwrap();
    let before = registry.budget_status().unwrap().used_bytes;
    assert!(matches!(
        prepared.open_native(
            &original.inputs(),
            &derived.inputs(),
            Configuration::default(),
            &control()
        ),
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
#[ignore = "requires hash-verified random technical Q8 GGUF and synthetic adapters"]
fn quantized_native_fork_denies_existing_session() {
    unsafe extern "C" {
        fn fork() -> i32;
        fn waitpid(pid: i32, status: *mut i32, options: i32) -> i32;
        fn _exit(status: i32) -> !;
    }
    let (cache, description, bytes, record) = fixture_q8(false);
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let original = signed_use(&bytes, &description);
    let derived = derivative_use(&record, &description);
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, MAX_FILE, BUDGET).unwrap();
    let mut prepared = shared
        .prepare_quantized(
            &registry,
            &description,
            &original.inputs(),
            &derived.inputs(),
            &record,
            profile(1),
        )
        .unwrap();
    let session = prepared
        .open_native(
            &original.inputs(),
            &derived.inputs(),
            Configuration::default(),
            &control(),
        )
        .unwrap();
    let child = unsafe { fork() };
    assert!(child >= 0);
    if child == 0 {
        let denied = session.test_role_mask().is_err();
        drop(session);
        unsafe { _exit(if denied { 0 } else { 1 }) }
    }
    let mut status = 0;
    assert_eq!(unsafe { waitpid(child, &mut status, 0) }, child);
    assert_eq!(status, 0);
    assert_eq!(session.test_role_mask().unwrap(), [true, false, false]);
    drop(session);
    drop(prepared);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}
