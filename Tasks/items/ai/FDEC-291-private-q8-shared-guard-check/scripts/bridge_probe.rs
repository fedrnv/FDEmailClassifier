// Included only in the isolated cfg(test) overlay. Never an admission API.
#[test]
#[ignore = "requires owner-private verified selected Q8 and synthetic authority"]
fn fdec291_selected_q8_shared_guard_probe() {
    use crate::models::ModelDigest;
    use crate::models::selected::manifest::shared::quantized::QuantizedFormat;
    use std::io::Write;

    let root = std::path::PathBuf::from(std::env::var_os("FDEC291_ROOT").unwrap());
    let mode = std::env::var("FDEC291_MODE").unwrap();
    assert!(mode == "default" || mode == "private");
    let manifest = fs::read(root.join("manifest.bin")).unwrap();
    let description = fs::read(root.join("description.bin")).unwrap();
    let metadata: serde_json::Value =
        serde_json::from_slice(&fs::read(root.join("metadata.json")).unwrap()).unwrap();
    let inputs: serde_json::Value =
        serde_json::from_slice(&fs::read(root.join("invented.json")).unwrap()).unwrap();
    assert_eq!(inputs["source"], "newly-invented");
    let body = inputs["body"].as_str().unwrap();
    let subject = inputs["subject"].as_str().unwrap();
    let system = inputs["system"].as_str().unwrap();
    assert!(
        !body.contains(['<', '>']) && !subject.contains(['<', '>']) && !system.contains(['<', '>'])
    );
    assert!(body.chars().any(|character| !character.is_ascii()));
    let manifest_digest = ModelDigest::parse(&format!("{:x}", Sha256::digest(&manifest))).unwrap();
    let selected =
        ManifestSelection::from_manifest(&manifest, manifest_digest, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &manifest).unwrap();
    let doc: serde_json::Value = serde_json::from_slice(&manifest).unwrap();
    let record = |name: &str| {
        let found = doc["files"]
            .as_array()
            .unwrap()
            .iter()
            .find(|row| row["path"] == name)
            .unwrap();
        json!({"sha256":found["sha256"],"size":found["size"]})
    };
    let lineage = json!({"schema":"fdec-quantized-shared-lineage/v1",
        "original_manifest_sha256":manifest_digest.to_hex(),
        "original_base":record("base/base-f16.gguf"),
        "derivative":{"sha256":metadata["q8_sha256"],"size":metadata["q8_size"]},
        "format":"Q8_0", "adapter_833":record("providers/833_step650/adapter-f16.gguf"),
        "adapter_1234":record("providers/1234_step960/adapter-f16.gguf")});
    let record = serde_json::to_vec(&lineage).unwrap();
    let original = signed_use(&manifest, &description);
    let derivative = derivative_use(&record, &description);
    let registry = SelectedRegistry::with_shared_linux_model_snapshots(
        &root.join("cache"),
        3 * 1024 * 1024 * 1024,
        4 * 1024 * 1024 * 1024,
    )
    .unwrap();
    let mut swapped = lineage.clone();
    swapped["adapter_833"] = lineage["adapter_1234"].clone();
    swapped["adapter_1234"] = lineage["adapter_833"].clone();
    let mut duplicated = lineage.clone();
    duplicated["adapter_833"] = lineage["adapter_1234"].clone();
    for altered in [swapped, duplicated] {
        let bad_record = serde_json::to_vec(&altered).unwrap();
        let bad_grant = derivative_use(&bad_record, &description);
        assert!(
            shared
                .prepare_quantized(
                    &registry,
                    &description,
                    &original.inputs(),
                    &bad_grant.inputs(),
                    &bad_record,
                    profile(7)
                )
                .is_err()
        );
    }
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    let mut prepared = shared
        .prepare_quantized(
            &registry,
            &description,
            &original.inputs(),
            &derivative.inputs(),
            &record,
            profile(7),
        )
        .unwrap();
    assert_eq!(
        prepared.checked().unwrap().format().unwrap(),
        QuantizedFormat::Q8_0
    );
    let retained = registry.budget_status().unwrap().used_bytes;
    let control = Control::new(Instant::now() + Duration::from_secs(900));
    let mut session = prepared
        .open_native(
            &original.inputs(),
            &derivative.inputs(),
            Configuration::default(),
            &control,
        )
        .unwrap();
    assert_eq!(session.test_role_mask().unwrap(), [true, true, true]);
    assert_eq!(registry.budget_status().unwrap().used_bytes, retained);

    let prefix = format!("<|im_start|>system\n{system}<|im_end|>\n<|im_start|>user\n");
    let suffix = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n";
    let safe = serde_json::to_string(&json!({"body":body,"subject":subject})).unwrap();
    let prompt = format!("{prefix}{safe}{suffix}");
    let span = prefix.len()..prefix.len() + safe.len();
    let mut denied = 0;
    for role in 0..3 {
        let (input, range, purpose) = if role == 2 {
            (safe.as_str(), 0..safe.len(), GuardPurpose::SelectedSecurity)
        } else {
            (
                prompt.as_str(),
                span.clone(),
                GuardPurpose::EvaluatedGeneral,
            )
        };
        let observed = session.fdec291_guard_span(role, input, range, purpose, &control);
        if mode == "default" {
            assert_eq!(observed, Err(InferenceError::BackendUnavailable));
            denied += 1;
        } else {
            assert_eq!(observed, Ok(()));
        }
    }
    let mut marker_rejections = 0;
    let mut wrong_purpose = 0;
    let mut bad_spans = 0;
    let mut cancellations = 0;
    if mode == "private" {
        let markers = [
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
        ];
        for marker in markers {
            let poisoned =
                serde_json::to_string(&json!({"body":marker,"subject":subject})).unwrap();
            let wrapped = format!("{prefix}{poisoned}{suffix}");
            for role in 0..3 {
                let (input, range, purpose) = if role == 2 {
                    (
                        poisoned.as_str(),
                        0..poisoned.len(),
                        GuardPurpose::SelectedSecurity,
                    )
                } else {
                    (
                        wrapped.as_str(),
                        prefix.len()..prefix.len() + poisoned.len(),
                        GuardPurpose::EvaluatedGeneral,
                    )
                };
                assert_eq!(
                    session.fdec291_guard_span(role, input, range, purpose, &control),
                    Err(InferenceError::InvalidInput)
                );
                marker_rejections += 1;
            }
        }
        for role in 0..3 {
            let wrong = if role == 2 {
                GuardPurpose::EvaluatedGeneral
            } else {
                GuardPurpose::SelectedSecurity
            };
            assert_eq!(
                session.fdec291_guard_span(role, &safe, 0..safe.len(), wrong, &control),
                Err(InferenceError::BackendUnavailable)
            );
            wrong_purpose += 1;
            let (input, range, purpose) = if role == 2 {
                (safe.as_str(), 1..safe.len(), GuardPurpose::SelectedSecurity)
            } else {
                (
                    prompt.as_str(),
                    span.start + 1..span.end,
                    GuardPurpose::EvaluatedGeneral,
                )
            };
            assert_eq!(
                session.fdec291_guard_span(role, input, range, purpose, &control),
                Err(InferenceError::InvalidInput)
            );
            bad_spans += 1;
            let stopped = Control::new(Instant::now() + Duration::from_secs(30));
            stopped.cancel();
            let (input, range) = if role == 2 {
                (safe.as_str(), 0..safe.len())
            } else {
                (prompt.as_str(), span.clone())
            };
            assert_eq!(
                session.fdec291_guard_span(role, input, range, purpose, &stopped),
                Err(InferenceError::Cancelled)
            );
            cancellations += 1;
        }
    }
    let security_before = session.test_features(2, &safe, &control).unwrap();
    for role in 0..2 {
        assert!(
            !session
                .test_features(role, &safe, &control)
                .unwrap()
                .is_empty()
        );
    }
    let security_after = session.test_features(2, &safe, &control).unwrap();
    assert_eq!(security_before.len(), 1024);
    assert!(security_before.iter().all(|x| x.is_finite()));
    assert!(
        security_before == security_after,
        "security repeat mismatch"
    );
    drop(session);
    assert_eq!(registry.budget_status().unwrap().used_bytes, retained);
    drop(prepared);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    #[cfg(feature = "synthetic-fixtures")]
    assert_eq!(crate::inference::test_shared_live_counts(), [0, 0, 0, 0]);
    let result = json!({"schema":"fdec291-probe/v1","mode":mode,"real_mail":false,
        "safe_allow":if mode=="private" {3} else {0},"default_deny":denied,
        "marker_rejections":marker_rejections,"wrong_purpose":wrong_purpose,
        "invalid_span":bad_spans,"cancelled":cancellations,"swapped_lineage_rejected":true,"duplicate_lineage_rejected":true,
        "security_feature_count":security_before.len(),"security_repeat_equal":true,
        "budget_released":true});
    let output = root.join(format!("{mode}-probe.json"));
    let mut file = fs::OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(output)
        .unwrap();
    file.write_all(&serde_json::to_vec(&result).unwrap())
        .unwrap();
    file.sync_all().unwrap();
}
