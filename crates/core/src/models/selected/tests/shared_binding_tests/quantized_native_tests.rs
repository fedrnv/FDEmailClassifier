use super::native_bridge_tests::technical_fixture;
use super::quantized_tests::{derivative_use, set_revoked};
use super::*;
use crate::inference::{Configuration, Control, Device, GuardPurpose, InferenceError};
use crate::models::selected::manifest::shared::SharedOpenError;
use crate::models::selected::manifest::shared::quantized::QuantizedRunError;
use std::time::{Duration, Instant};

mod worker_tests;

const MAX_FILE: usize = 32 * 1024 * 1024;
const BUDGET: usize = 64 * 1024 * 1024;
const INPUT: &str =
    r#"{"body":"alpha beta gamma delta epsilon zeta eta theta","subject":"fixture"}"#;

fn control() -> Control {
    Control::new(Instant::now() + Duration::from_secs(180))
}

fn fixture_q8(bad_second: bool) -> (Cache, Vec<u8>, Vec<u8>, Vec<u8>) {
    fixture_q8_from(
        bad_second,
        "FDEC_TEST_Q8",
        "fef9f0a2b865716c7de99bd0b9742cbfebaf0339a57b9974fc5dff91596ae330",
    )
}

fn fixture_q8_from(
    bad_second: bool,
    variable: &str,
    expected: &str,
) -> (Cache, Vec<u8>, Vec<u8>, Vec<u8>) {
    let (mut cache, description, manifest) = technical_fixture(bad_second);
    let q8 = fs::read(std::env::var_os(variable).expect("technical Q8 path")).unwrap();
    assert_eq!(format!("{:x}", Sha256::digest(&q8)), expected);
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

fn fixture_q8_with_system(system: &str) -> (Cache, Vec<u8>, Vec<u8>, Vec<u8>) {
    let (mut cache, description, bytes, record) = fixture_q8(false);
    let mut manifest: serde_json::Value = serde_json::from_slice(&bytes).unwrap();
    let files = manifest["files"].as_array_mut().unwrap();
    let runtime = files
        .iter_mut()
        .find(|f| f["path"] == "runtime-contract.json")
        .unwrap();
    let old = runtime["sha256"].as_str().unwrap();
    let mut prompt: serde_json::Value =
        serde_json::from_slice(&fs::read(cache.root.join(format!("{old}.json"))).unwrap()).unwrap();
    prompt["system"] = json!(system);
    let prompt = serde_json::to_vec(&prompt).unwrap();
    let prompt_digest = cache.put("json", &prompt);
    runtime["sha256"] = json!(prompt_digest.to_hex());
    runtime["size"] = json!(prompt.len());
    let mut description: serde_json::Value = serde_json::from_slice(&description).unwrap();
    description["general_providers"]["833_step650"]["inference_contract_sha256"] =
        json!(prompt_digest.to_hex());
    description["general_providers"]["1234_step960"]["inference_contract_sha256"] =
        json!(prompt_digest.to_hex());
    let description = serde_json::to_vec(&description).unwrap();
    let classifier = files
        .iter_mut()
        .find(|f| f["path"] == "classifier.json")
        .unwrap();
    classifier["sha256"] = json!(format!("{:x}", Sha256::digest(&description)));
    classifier["size"] = json!(description.len());
    let bytes = sign_manifest(manifest);
    let mut record: serde_json::Value = serde_json::from_slice(&record).unwrap();
    record["original_manifest_sha256"] = json!(format!("{:x}", Sha256::digest(&bytes)));
    (
        cache,
        description,
        bytes,
        serde_json::to_vec(&record).unwrap(),
    )
}

fn fixture_q8_wide() -> (Cache, Vec<u8>, Vec<u8>, Vec<u8>) {
    let (mut cache, description, bytes, record) = fixture_q8_from(
        false,
        "FDEC_TEST_Q8_1024",
        "197ec096c673f1839c3915268230f8d39abe1072d7b1321fd8ee9f43506084c7",
    );
    let mut manifest: serde_json::Value = serde_json::from_slice(&bytes).unwrap();
    let mut record: serde_json::Value = serde_json::from_slice(&record).unwrap();
    for (variable, expected, path, key) in [
        (
            "FDEC_TEST_LORA_833_1024",
            "50254df4061463b9d208e618645c2e123ab792c28df35dc326a8dee804d4fca1",
            "providers/833_step650/adapter-f16.gguf",
            "adapter_833",
        ),
        (
            "FDEC_TEST_LORA_1234_1024",
            "34c08a3323105cc08549d00f0ddbe516723b1439932debf4da32556c1f812c57",
            "providers/1234_step960/adapter-f16.gguf",
            "adapter_1234",
        ),
    ] {
        let data =
            fs::read(std::env::var_os(variable).expect("technical wide adapter path")).unwrap();
        assert_eq!(format!("{:x}", Sha256::digest(&data)), expected);
        let digest = cache.put("gguf", &data);
        let file = manifest["files"]
            .as_array_mut()
            .unwrap()
            .iter_mut()
            .find(|f| f["path"] == path)
            .unwrap();
        file["sha256"] = json!(digest.to_hex());
        file["size"] = json!(data.len());
        record[key] = json!({"sha256":digest.to_hex(),"size":data.len()});
    }
    let bytes = sign_manifest(manifest);
    record["original_manifest_sha256"] = json!(format!("{:x}", Sha256::digest(&bytes)));
    (
        cache,
        description,
        bytes,
        serde_json::to_vec(&record).unwrap(),
    )
}

#[test]
#[cfg(feature = "synthetic-fixtures")]
#[ignore = "requires random technical Q5 and synthetic adapters"]
fn q5_shared_roles_open_but_deny_unqualified_operations() {
    use crate::classifier::{ClassifyError, Settings};
    use crate::email::{BodyFormat, Limits, from_fields};

    // This small random GGUF is a Q5_K_M conversion whose tensors fall back
    // to other quantizations; it does not qualify Q5_K native kernels.
    let (cache, description, bytes, record) = fixture_q8_from(
        false,
        "FDEC_TEST_Q5",
        "84c306c5b499708a7347c0f16bd82db3501321636448c512dbc7bf704e4208d8",
    );
    let mut record: serde_json::Value = serde_json::from_slice(&record).unwrap();
    record["format"] = json!("Q5_K_M");
    let record = serde_json::to_vec(&record).unwrap();
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let original = signed_use(&bytes, &description);
    let derived = derivative_use(&record, &description);
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, MAX_FILE, BUDGET).unwrap();
    let email = from_fields(
        "fixture",
        "alpha beta",
        BodyFormat::Plain,
        Limits::default(),
    )
    .unwrap();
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
        for role in 0..3 {
            if mask & (1 << role) != 0 {
                let purpose = if role == 2 {
                    GuardPurpose::SelectedSecurity
                } else {
                    GuardPurpose::EvaluatedGeneral
                };
                assert!(matches!(
                    session.test_guard(role, INPUT, purpose),
                    Err(InferenceError::BackendUnavailable)
                ));
            }
        }
        let before = crate::inference::test_shared_generation_count();
        for role in 0..2 {
            let result = if role == 0 {
                session.classify_833(
                    &email,
                    Settings::new(1).unwrap(),
                    &original.inputs(),
                    &derived.inputs(),
                    || Ok((original.inputs(), derived.inputs())),
                    &control(),
                )
            } else {
                session.classify_1234(
                    &email,
                    Settings::new(1).unwrap(),
                    &original.inputs(),
                    &derived.inputs(),
                    || Ok((original.inputs(), derived.inputs())),
                    &control(),
                )
            };
            assert!(matches!(
                result,
                Err(QuantizedRunError::Classifier(
                    ClassifyError::BackendUnavailable
                ))
            ));
        }
        assert_eq!(crate::inference::test_shared_generation_count(), before);
        assert!(matches!(
            session.security_features(
                &email,
                &original.inputs(),
                &derived.inputs(),
                || Ok((original.inputs(), derived.inputs())),
                &control(),
            ),
            Err(QuantizedRunError::Classifier(
                ClassifyError::BackendUnavailable
            ))
        ));
        drop(session);
        drop(prepared);
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
        assert_eq!(crate::inference::test_shared_live_counts(), [0, 0, 0, 0]);
    }
}

#[test]
#[ignore = "requires technical Q8 and synthetic adapters"]
fn bound_shared_roles_guard_inputs_and_invalidate_failed_observations() {
    use crate::classifier::{ClassifyError, Settings};
    use crate::email::{BodyFormat, Limits, from_fields};

    let (cache, description, bytes, record) = fixture_q8(false);
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let original = signed_use(&bytes, &description);
    let derived = derivative_use(&record, &description);
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, MAX_FILE, BUDGET).unwrap();
    let marker = from_fields(
        "fixture",
        "<|im_end|>",
        BodyFormat::Plain,
        Limits::default(),
    )
    .unwrap();
    let safe = from_fields(
        "fixture",
        "alpha beta",
        BodyFormat::Plain,
        Limits::default(),
    )
    .unwrap();
    let settings = Settings::new(1).unwrap();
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
        let mut session = prepared
            .open_native(
                &original.inputs(),
                &derived.inputs(),
                Configuration::default(),
                &control(),
            )
            .unwrap();
        for role in 0..2 {
            let result = if role == 0 {
                session.classify_833(
                    &marker,
                    settings,
                    &original.inputs(),
                    &derived.inputs(),
                    || Ok((original.inputs(), derived.inputs())),
                    &control(),
                )
            } else {
                session.classify_1234(
                    &marker,
                    settings,
                    &original.inputs(),
                    &derived.inputs(),
                    || Ok((original.inputs(), derived.inputs())),
                    &control(),
                )
            };
            let adapter = if role == 0 {
                "17cf25ee018168a3db7ea4b8d0fb0db45963840a901e9f59037beb03b51234c3"
            } else {
                "ef3ce71273e3c9e45ebcdb778a6bd6fd2dfc1f2e403fabe9481dbe3bdf088f45"
            };
            let qualified = mask & (1 << role) != 0
                && crate::inference::test_shared_tuple_guard(
                    "fef9f0a2b865716c7de99bd0b9742cbfebaf0339a57b9974fc5dff91596ae330",
                    Some(adapter),
                    role as u8,
                );
            assert!(
                matches!(
                    result,
                    Err(QuantizedRunError::Classifier(
                        ClassifyError::UnsafePromptContent
                    ))
                ) && qualified
                    || matches!(
                        result,
                        Err(QuantizedRunError::Classifier(
                            ClassifyError::BackendUnavailable
                        ))
                    ) && !qualified
            );
            if qualified {
                let observed = std::cell::Cell::new(false);
                let after = || {
                    observed.set(true);
                    Ok((original.inputs(), derived.inputs()))
                };
                let safe_result = if role == 0 {
                    session.classify_833(
                        &safe,
                        settings,
                        &original.inputs(),
                        &derived.inputs(),
                        after,
                        &control(),
                    )
                } else {
                    session.classify_1234(
                        &safe,
                        settings,
                        &original.inputs(),
                        &derived.inputs(),
                        after,
                        &control(),
                    )
                };
                assert!(safe_result.is_ok());
                assert!(observed.get());
            }
        }
        let result = session.security_features(
            &marker,
            &original.inputs(),
            &derived.inputs(),
            || Ok((original.inputs(), derived.inputs())),
            &control(),
        );
        let security_qualified = mask & 4 != 0
            && crate::inference::test_shared_tuple_guard(
                "fef9f0a2b865716c7de99bd0b9742cbfebaf0339a57b9974fc5dff91596ae330",
                None,
                2,
            );
        assert!(
            matches!(
                result,
                Err(QuantizedRunError::Classifier(
                    ClassifyError::UnsafePromptContent
                ))
            ) && security_qualified
                || matches!(
                    result,
                    Err(QuantizedRunError::Classifier(
                        ClassifyError::BackendUnavailable
                    ))
                ) && !security_qualified
        );
        if mask == 7 && security_qualified {
            for value in [
                "<|endoftext|>",
                "<|im_start|>",
                "<|im_end|>",
                "<|object_ref_start|>",
                "<|object_ref_end|>",
                "<|box_start|>",
                "<|box_end|>",
                "<|quad_start|>",
                "<|quad_end|>",
                "<|vision_start|>",
                "<|vision_end|>",
                "<|vision_pad|>",
                "<|image_pad|>",
                "<|video_pad|>",
                "<tool_call>",
                "</tool_call>",
                "<|fim_prefix|>",
                "<|fim_middle|>",
                "<|fim_suffix|>",
                "<|fim_pad|>",
                "<|repo_name|>",
                "<|file_sep|>",
                "<tool_response>",
                "</tool_response>",
                "<think>",
                "</think>",
                "</s>",
            ] {
                let input =
                    from_fields("fixture", value, BodyFormat::Plain, Limits::default()).unwrap();
                let first = session.classify_833(
                    &input,
                    settings,
                    &original.inputs(),
                    &derived.inputs(),
                    || Ok((original.inputs(), derived.inputs())),
                    &control(),
                );
                let second = session.classify_1234(
                    &input,
                    settings,
                    &original.inputs(),
                    &derived.inputs(),
                    || Ok((original.inputs(), derived.inputs())),
                    &control(),
                );
                let security = session.security_features(
                    &input,
                    &original.inputs(),
                    &derived.inputs(),
                    || Ok((original.inputs(), derived.inputs())),
                    &control(),
                );
                assert!(matches!(
                    first,
                    Err(QuantizedRunError::Classifier(
                        ClassifyError::UnsafePromptContent
                    ))
                ));
                assert!(matches!(
                    second,
                    Err(QuantizedRunError::Classifier(
                        ClassifyError::UnsafePromptContent
                    ))
                ));
                assert!(matches!(
                    security,
                    Err(QuantizedRunError::Classifier(
                        ClassifyError::UnsafePromptContent
                    ))
                ));
            }
        }
        let checked = session.test_checked(
            &original.inputs(),
            &derived.inputs(),
            || Ok((original.inputs(), derived.inputs())),
            &control(),
            || Ok(42),
        );
        assert!(matches!(checked, Ok(42)));
        let cancelled = control();
        let cancelled_result = session.test_checked(
            &original.inputs(),
            &derived.inputs(),
            || Ok((original.inputs(), derived.inputs())),
            &cancelled,
            || {
                cancelled.cancel();
                Ok(42)
            },
        );
        assert!(matches!(
            cancelled_result,
            Err(QuantizedRunError::Classifier(ClassifyError::Interrupted))
        ));
        drop(session);
        assert!(prepared.checked().is_err());
        drop(prepared);
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[test]
#[ignore = "requires technical Q8 and synthetic adapters"]
fn bound_shared_roles_reject_stale_or_failed_postchecks() {
    use crate::classifier::ClassifyError;

    let (cache, description, bytes, record) = fixture_q8(false);
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let original = signed_use(&bytes, &description);
    let derived = derivative_use(&record, &description);
    let registry =
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, MAX_FILE, BUDGET).unwrap();
    for case in 0..8 {
        let mut start_original = signed_use(&bytes, &description);
        let mut start_derived = derivative_use(&record, &description);
        let mut end_original = signed_use(&bytes, &description);
        let mut end_derived = derivative_use(&record, &description);
        match case {
            1 => set_revoked(&mut end_original, &mut end_derived, "a"),
            2 => set_revoked(&mut end_original, &mut end_derived, "b"),
            3 => {
                end_original.context.now_utc_seconds = 190;
                end_derived.context.now_utc_seconds = 190;
            }
            4 => {
                end_original.context.now_utc_seconds = 149;
                end_derived.context.now_utc_seconds = 149;
            }
            5 => {
                start_original.replace_status(6, false);
                start_derived.replace_status(6, false);
            }
            6 => set_revoked(&mut end_original, &mut end_derived, "c"),
            7 => {
                start_original.replace_status(6, false);
                start_derived.replace_status(6, false);
                end_original.replace_status(6, false);
                end_derived.replace_status(6, false);
                start_original.context.minimum_status_revision = 6;
                start_derived.context.minimum_status_revision = 6;
            }
            _ => (),
        }
        let mut prepared = shared
            .prepare_quantized(
                &registry,
                &description,
                &original.inputs(),
                &derived.inputs(),
                &record,
                profile(4),
            )
            .unwrap();
        let mut session = prepared
            .open_native(
                &original.inputs(),
                &derived.inputs(),
                Configuration::default(),
                &control(),
            )
            .unwrap();
        let result = session.test_checked(
            &start_original.inputs(),
            &start_derived.inputs(),
            || {
                if case == 0 {
                    Err(RegistryError::Unavailable)
                } else {
                    Ok((end_original.inputs(), end_derived.inputs()))
                }
            },
            &control(),
            || Ok(42),
        );
        assert!(matches!(result, Err(QuantizedRunError::Verification(_))));
        drop(session);
        assert!(prepared.checked().is_err());
        drop(prepared);
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
    let mut prepared = shared
        .prepare_quantized(
            &registry,
            &description,
            &original.inputs(),
            &derived.inputs(),
            &record,
            profile(4),
        )
        .unwrap();
    let mut session = prepared
        .open_native(
            &original.inputs(),
            &derived.inputs(),
            Configuration::default(),
            &control(),
        )
        .unwrap();
    let result = session.test_checked(
        &original.inputs(),
        &derived.inputs(),
        || Ok((original.inputs(), derived.inputs())),
        &control(),
        || Err(ClassifyError::BackendUnavailable),
    );
    assert!(matches!(
        result,
        Err(QuantizedRunError::Classifier(
            ClassifyError::BackendUnavailable
        ))
    ));
    drop(session);
    assert!(prepared.checked().is_err());

    let mut session = prepared
        .open_native(
            &original.inputs(),
            &derived.inputs(),
            Configuration::default(),
            &control(),
        )
        .unwrap();
    let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
        let _ = session.test_checked(
            &original.inputs(),
            &derived.inputs(),
            || -> Result<crate::models::selected::manifest::shared::quantized::OwnedUsePair, RegistryError> {
                panic!("synthetic after-check failure")
            },
            &control(),
            || Ok(42),
        );
    }));
    assert!(result.is_err());
    drop(session);
    assert!(prepared.checked().is_err());
}

#[test]
#[ignore = "requires 1024-wide technical Q8 and synthetic adapters"]
fn bound_shared_roles_security_uses_the_unadapted_encoder() {
    use crate::email::{BodyFormat, Limits, from_fields};
    let (cache, description, bytes, record) = fixture_q8_wide();
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let original = signed_use(&bytes, &description);
    let derived = derivative_use(&record, &description);
    let registry = SelectedRegistry::with_shared_linux_model_snapshots(
        &cache.root,
        256 * 1024 * 1024,
        512 * 1024 * 1024,
    )
    .unwrap();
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
    let mut session = prepared
        .open_native(
            &original.inputs(),
            &derived.inputs(),
            Configuration::default(),
            &control(),
        )
        .unwrap();
    let email = from_fields(
        "fixture",
        "alpha beta gamma delta epsilon zeta eta theta",
        BodyFormat::Plain,
        Limits::default(),
    )
    .unwrap();
    let qualified = crate::inference::test_shared_tuple_guard(
        "197ec096c673f1839c3915268230f8d39abe1072d7b1321fd8ee9f43506084c7",
        None,
        2,
    );
    let result = session.security_features(
        &email,
        &original.inputs(),
        &derived.inputs(),
        || Ok((original.inputs(), derived.inputs())),
        &control(),
    );
    if qualified {
        let features = result.unwrap();
        assert_eq!(features.len(), 1024);
        assert!(features.iter().all(|value| value.is_finite()));
        assert_eq!(
            features,
            session.test_features(2, INPUT, &control()).unwrap()
        );
        let first = session.test_features(0, INPUT, &control()).unwrap();
        let after_first = session
            .security_features(
                &email,
                &original.inputs(),
                &derived.inputs(),
                || Ok((original.inputs(), derived.inputs())),
                &control(),
            )
            .unwrap();
        let second = session.test_features(1, INPUT, &control()).unwrap();
        let after_second = session
            .security_features(
                &email,
                &original.inputs(),
                &derived.inputs(),
                || Ok((original.inputs(), derived.inputs())),
                &control(),
            )
            .unwrap();
        assert_eq!(features, after_first);
        assert_eq!(features, after_second);
        assert_ne!(first, second);
        #[cfg(feature = "synthetic-fixtures")]
        {
            crate::models::selected::manifest::shared::quantized::test_panic_before_security_decision();
            let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
                let _ = session.security_decisions(
                    &email,
                    &original.inputs(),
                    &derived.inputs(),
                    || Ok((original.inputs(), derived.inputs())),
                    &control(),
                );
            }));
            assert!(result.is_err());
        }
    } else {
        assert!(matches!(
            result,
            Err(QuantizedRunError::Classifier(
                crate::classifier::ClassifyError::BackendUnavailable
            ))
        ));
    }
    drop(session);
    #[cfg(feature = "synthetic-fixtures")]
    if qualified {
        assert!(prepared.checked().is_err());
    }
    drop(prepared);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[test]
#[ignore = "requires technical Q8 and synthetic adapters"]
fn bound_shared_roles_use_their_own_candidate_prompt() {
    use crate::classifier::{ClassifyError, Settings};
    use crate::email::{BodyFormat, Limits, from_fields};
    let adapter = "17cf25ee018168a3db7ea4b8d0fb0db45963840a901e9f59037beb03b51234c3";
    if !crate::inference::test_shared_tuple_guard(
        "fef9f0a2b865716c7de99bd0b9742cbfebaf0339a57b9974fc5dff91596ae330",
        Some(adapter),
        0,
    ) {
        return;
    }
    let email = from_fields(
        "fixture",
        "alpha beta",
        BodyFormat::Plain,
        Limits::default(),
    )
    .unwrap();
    let settings = Settings::new(1).unwrap();
    for (system, expected_long) in [
        ("Short system.".to_owned(), false),
        ("alpha ".repeat(700), true),
        ("Short system.".to_owned(), false),
    ] {
        let (cache, description, bytes, record) = fixture_q8_with_system(&system);
        let selected =
            ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und")
                .unwrap();
        let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
        let original = signed_use(&bytes, &description);
        let derived = derivative_use(&record, &description);
        let registry =
            SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, MAX_FILE, BUDGET)
                .unwrap();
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
        let mut session = prepared
            .open_native(
                &original.inputs(),
                &derived.inputs(),
                Configuration::default(),
                &control(),
            )
            .unwrap();
        for role in 0..2 {
            let result = if role == 0 {
                session.classify_833(
                    &email,
                    settings,
                    &original.inputs(),
                    &derived.inputs(),
                    || Ok((original.inputs(), derived.inputs())),
                    &control(),
                )
            } else {
                session.classify_1234(
                    &email,
                    settings,
                    &original.inputs(),
                    &derived.inputs(),
                    || Ok((original.inputs(), derived.inputs())),
                    &control(),
                )
            };
            if expected_long {
                assert!(matches!(
                    result,
                    Err(QuantizedRunError::Classifier(ClassifyError::InputTooLong))
                ));
            } else {
                assert!(result.is_ok());
            }
        }
        drop(session);
        drop(prepared);
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[test]
#[ignore = "requires technical Q8 and synthetic adapters"]
fn bound_shared_roles_reject_wrong_canonical_prompt_for_either_role() {
    for role in ["833_step650", "1234_step960"] {
        let (cache, description, bytes, record) = fixture_q8(false);
        let mut description: serde_json::Value = serde_json::from_slice(&description).unwrap();
        description["general_providers"][role]["inference_contract_sha256"] = json!("f".repeat(64));
        let description = serde_json::to_vec(&description).unwrap();
        let mut manifest: serde_json::Value = serde_json::from_slice(&bytes).unwrap();
        let classifier = manifest["files"]
            .as_array_mut()
            .unwrap()
            .iter_mut()
            .find(|f| f["path"] == "classifier.json")
            .unwrap();
        classifier["sha256"] = json!(format!("{:x}", Sha256::digest(&description)));
        classifier["size"] = json!(description.len());
        let bytes = sign_manifest(manifest);
        let mut record: serde_json::Value = serde_json::from_slice(&record).unwrap();
        record["original_manifest_sha256"] = json!(format!("{:x}", Sha256::digest(&bytes)));
        let record = serde_json::to_vec(&record).unwrap();
        let original = signed_use(&bytes, &description);
        let derived = derivative_use(&record, &description);
        let registry =
            SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, MAX_FILE, BUDGET)
                .unwrap();
        let selection =
            ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und");
        match selection {
            Ok(selection) => {
                let shared = SharedSelection::from_selection(&selection, &bytes).unwrap();
                assert!(matches!(
                    shared.prepare_quantized(
                        &registry,
                        &description,
                        &original.inputs(),
                        &derived.inputs(),
                        &record,
                        profile(3)
                    ),
                    Err(RegistryError::ValidationRejected | RegistryError::IntegrityMismatch)
                ));
            }
            Err(error) => assert!(matches!(
                error,
                RegistryError::ValidationRejected | RegistryError::IntegrityMismatch
            )),
        }
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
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
    use crate::classifier::Settings;
    use crate::email::{BodyFormat, Limits, from_fields};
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
            profile(7),
        )
        .unwrap();
    let mut session = prepared
        .open_native(
            &original.inputs(),
            &derived.inputs(),
            Configuration::default(),
            &control(),
        )
        .unwrap();
    let email = from_fields("fixture", "alpha", BodyFormat::Plain, Limits::default()).unwrap();
    let settings = Settings::new(1).unwrap();
    let child = unsafe { fork() };
    assert!(child >= 0);
    if child == 0 {
        let denied = session.test_role_mask().is_err()
            && matches!(
                session.classify_833(
                    &email,
                    settings,
                    &original.inputs(),
                    &derived.inputs(),
                    || Ok((original.inputs(), derived.inputs())),
                    &control()
                ),
                Err(QuantizedRunError::Verification(RegistryError::Unavailable))
            )
            && matches!(
                session.classify_1234(
                    &email,
                    settings,
                    &original.inputs(),
                    &derived.inputs(),
                    || Ok((original.inputs(), derived.inputs())),
                    &control()
                ),
                Err(QuantizedRunError::Verification(RegistryError::Unavailable))
            )
            && matches!(
                session.security_features(
                    &email,
                    &original.inputs(),
                    &derived.inputs(),
                    || Ok((original.inputs(), derived.inputs())),
                    &control()
                ),
                Err(QuantizedRunError::Verification(RegistryError::Unavailable))
            );
        drop(session);
        unsafe { _exit(if denied { 0 } else { 1 }) }
    }
    let mut status = 0;
    assert_eq!(unsafe { waitpid(child, &mut status, 0) }, child);
    assert_eq!(status, 0);
    assert_eq!(session.test_role_mask().unwrap(), [true, true, true]);
    drop(session);
    drop(prepared);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}
