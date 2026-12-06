// Included only in the private synthetic test source copy.
#[allow(unsafe_code)]
unsafe extern "C" {
    fn fdec307_q5_take_nodes() -> i32;
}

#[allow(unsafe_code)]
fn fdec307_take_nodes() -> i32 {
    unsafe { fdec307_q5_take_nodes() }
}

#[test]
#[ignore = "requires random wide F16/Q5_K fixtures and synthetic adapters"]
fn fdec307_q5_k_native_observation() {
    use crate::classifier::{ClassifyError, Settings};
    use crate::email::{BodyFormat, Limits, from_fields};

    let mode = std::env::var("FDEC307_MODE").unwrap();
    assert!(mode == "default" || mode == "qualified");
    let (mut cache, _, description, mut manifest, _) = fixture();
    let fixtures = [
        ("FDEC307_F16", "584453e743eca24fb8b2902158c3e537d88db45a655d7322b0aa28d1b13691c5", "base/base-f16.gguf"),
        ("FDEC307_ADAPTER_833", "50254df4061463b9d208e618645c2e123ab792c28df35dc326a8dee804d4fca1", "providers/833_step650/adapter-f16.gguf"),
        ("FDEC307_ADAPTER_1234", "34c08a3323105cc08549d00f0ddbe516723b1439932debf4da32556c1f812c57", "providers/1234_step960/adapter-f16.gguf"),
    ];
    for (variable, expected, path) in fixtures {
        let data = fs::read(std::env::var_os(variable).unwrap()).unwrap();
        assert_eq!(format!("{:x}", Sha256::digest(&data)), expected);
        let digest = cache.put("gguf", &data);
        let entry = manifest["files"].as_array_mut().unwrap().iter_mut()
            .find(|item| item["path"] == path).unwrap();
        entry["sha256"] = json!(digest.to_hex());
        entry["size"] = json!(data.len());
    }
    let q5 = fs::read(std::env::var_os("FDEC307_Q5").unwrap()).unwrap();
    let q5_hash = "82375ce4e708eac9cb5e33c70872a0b2a724b3db6b60d8b5df13a071c7b6b9da";
    assert_eq!(format!("{:x}", Sha256::digest(&q5)), q5_hash);
    let q5_size = q5.len();
    let q5_digest = cache.put("gguf", &q5);
    drop(q5);
    let bytes = sign_manifest(manifest);
    let document: serde_json::Value = serde_json::from_slice(&bytes).unwrap();
    let entry = |path: &str| {
        let item = document["files"].as_array().unwrap().iter().find(|f| f["path"] == path).unwrap();
        json!({"sha256":item["sha256"],"size":item["size"]})
    };
    let lineage = serde_json::to_vec(&json!({"schema":"fdec-quantized-shared-lineage/v1",
        "original_manifest_sha256":format!("{:x}",Sha256::digest(&bytes)),
        "original_base":entry("base/base-f16.gguf"),
        "derivative":{"sha256":q5_digest.to_hex(),"size":q5_size},
        "format":"Q5_K_M","adapter_833":entry("providers/833_step650/adapter-f16.gguf"),
        "adapter_1234":entry("providers/1234_step960/adapter-f16.gguf")})).unwrap();
    let selected = ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let original = signed_use(&bytes, &description);
    let derived = derivative_use(&lineage, &description);
    let registry = SelectedRegistry::with_shared_linux_model_snapshots(
        &cache.root, 512 * 1024 * 1024, 1024 * 1024 * 1024,
    ).unwrap();
    let config = Configuration { context_tokens: 2048, threads: 2, ..Configuration::default() };
    let expected = mode == "qualified";
    for (adapter, role) in [
        (Some("50254df4061463b9d208e618645c2e123ab792c28df35dc326a8dee804d4fca1"), 0),
        (Some("34c08a3323105cc08549d00f0ddbe516723b1439932debf4da32556c1f812c57"), 1),
        (None, 2),
    ] {
        assert_eq!(crate::inference::test_shared_tuple_guard(q5_hash, adapter, role), expected);
    }
    let mut baseline = Vec::new();
    if expected {
        let mut prepared = shared.prepare(&registry, &description, &original.inputs(), profile(7)).unwrap();
        let mut group = prepared.open_native(&original.inputs(), config, &control()).unwrap();
        assert_eq!(group.test_role_mask().unwrap(), [true, true, true]);
        for role in [2, 0, 2, 1, 2, 0, 1] {
            fdec307_take_nodes();
            let a = group.test_features(role, INPUT, &control()).unwrap();
            assert_eq!(fdec307_take_nodes(), 0, "F16 control observed Q5_K");
            assert_eq!(a.len(), 1024);
            assert!(a.iter().all(|v| v.is_finite()));
            assert!(a == group.test_features(role, INPUT, &control()).unwrap(), "F16 repeated features changed");
            assert_eq!(fdec307_take_nodes(), 0);
            baseline.push(a);
        }
        assert!(baseline[0] == baseline[2] && baseline[0] == baseline[4], "F16 base changed after adapter switches");
        assert!(baseline[1] == baseline[5] && baseline[3] == baseline[6], "F16 adapters changed after switching");
        assert!(baseline[1] != baseline[0] && baseline[3] != baseline[0] && baseline[1] != baseline[3], "F16 adapters not independently effective");
        drop(group);
        drop(prepared);
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
        assert_eq!(crate::inference::test_shared_live_counts(), [0, 0, 0, 0]);
    }
    let mut prepared = shared.prepare_quantized(
        &registry, &description, &original.inputs(), &derived.inputs(), &lineage, profile(7),
    ).unwrap();
    let cancelled = control();
    cancelled.cancel();
    assert!(matches!(prepared.open_native(&original.inputs(), &derived.inputs(), config, &cancelled),
        Err(SharedOpenError::Native(InferenceError::Cancelled))));
    let during_open = control();
    crate::inference::test_cancel_after_shared_base();
    assert!(matches!(prepared.open_native(&original.inputs(), &derived.inputs(), config, &during_open),
        Err(SharedOpenError::Native(InferenceError::Cancelled))));
    assert!(during_open.is_cancelled());
    assert_eq!(crate::inference::test_shared_live_counts(), [0, 0, 0, 0]);
    let mut session = prepared.open_native(&original.inputs(), &derived.inputs(), config, &control()).unwrap();
    assert_eq!(session.test_role_mask().unwrap(), [true, true, true]);
    let email = from_fields("fixture", "alpha beta gamma delta epsilon zeta eta theta", BodyFormat::Plain, Limits::default()).unwrap();
    crate::inference::test_shared_output(false);
    if expected {
        let mut observed = Vec::new();
        for (index, role) in [2, 0, 2, 1, 2, 0, 1].into_iter().enumerate() {
            fdec307_take_nodes();
            let first = session.test_features(role, INPUT, &control()).unwrap();
            let nodes = fdec307_take_nodes();
            assert!(nodes > 0, "no executed Q5_K matmul");
            assert_eq!(first.len(), 1024);
            assert!(first.iter().all(|v| v.is_finite()));
            assert!(first == session.test_features(role, INPUT, &control()).unwrap(), "Q5 repeated features changed");
            assert!(fdec307_take_nodes() > 0);
            let mut max_abs = 0.0_f32;
            for (a, b) in first.iter().zip(&baseline[index]) {
                let delta = (a-b).abs();
                assert!(delta.is_finite(), "non-finite synthetic drift");
                max_abs = max_abs.max(delta);
            }
            eprintln!("FDEC307 synthetic role={role} q5_matmul_nodes={nodes} max_abs_f16={max_abs:.9}");
            observed.push(first);
        }
        assert!(observed[0] == observed[2] && observed[0] == observed[4], "Q5 base changed after adapter switches");
        assert!(observed[1] == observed[5] && observed[3] == observed[6], "Q5 adapters changed after switching");
        assert!(observed[1] != observed[0] && observed[3] != observed[0] && observed[1] != observed[3], "Q5 adapters not independently effective");
        assert!(observed[0] == session.test_features(2, INPUT, &control()).unwrap(), "Q5 base changed");
        for role in 0..2 {
            fdec307_take_nodes();
            let before = crate::inference::test_shared_generation_count();
            let result = if role == 0 {
                session.classify_833(&email, Settings::new(1).unwrap(), &original.inputs(), &derived.inputs(),
                    || Ok((original.inputs(), derived.inputs())), &control())
            } else {
                session.classify_1234(&email, Settings::new(1).unwrap(), &original.inputs(), &derived.inputs(),
                    || Ok((original.inputs(), derived.inputs())), &control())
            };
            let result = result.unwrap_or_else(|_| panic!("qualified technical classification failed"));
            assert_eq!(result.attempts, 1);
            eprintln!("FDEC307 synthetic general role={role} origin={:?} status={:?} attempts={}",
                result.origin, result.classification.status, result.attempts);
            assert!(crate::inference::test_shared_generation_count() > before);
            assert!(fdec307_take_nodes() > 0, "qualified generation lacked Q5_K matmul");
        }
        fdec307_take_nodes();
        let security = session.security_features(&email, &original.inputs(), &derived.inputs(),
            || Ok((original.inputs(), derived.inputs())), &control()).unwrap();
        assert!(security == observed[0], "Q5 security base features changed");
        assert!(fdec307_take_nodes() > 0, "security lacked Q5_K matmul");
        eprintln!("FDEC307 qualified complete roles=3");
    } else {
        fdec307_take_nodes();
        let before = crate::inference::test_shared_generation_count();
        for role in 0..2 {
            let result = if role == 0 {
                session.classify_833(&email, Settings::new(1).unwrap(), &original.inputs(), &derived.inputs(),
                    || Ok((original.inputs(), derived.inputs())), &control())
            } else {
                session.classify_1234(&email, Settings::new(1).unwrap(), &original.inputs(), &derived.inputs(),
                    || Ok((original.inputs(), derived.inputs())), &control())
            };
            assert!(matches!(result, Err(QuantizedRunError::Classifier(ClassifyError::BackendUnavailable))));
        }
        assert!(matches!(session.security_features(&email, &original.inputs(), &derived.inputs(),
            || Ok((original.inputs(), derived.inputs())), &control()),
            Err(QuantizedRunError::Classifier(ClassifyError::BackendUnavailable))));
        assert_eq!(crate::inference::test_shared_generation_count(), before);
        assert_eq!(fdec307_take_nodes(), 0, "denied route performed Q5_K matmul");
        eprintln!("FDEC307 default denied roles=3");
    }
    drop(session);
    drop(prepared);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    assert_eq!(crate::inference::test_shared_live_counts(), [0, 0, 0, 0]);
}
