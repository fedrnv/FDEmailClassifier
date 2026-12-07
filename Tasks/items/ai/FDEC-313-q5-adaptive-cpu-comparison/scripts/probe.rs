// Private diagnostic only. This does not admit a model or authorize real mail.
#[test]
#[ignore = "requires private selected Q5 or random technical fixtures"]
fn fdec313_adaptive_context_probe() {
    use crate::classifier::{self, Settings};
    use crate::email::{BodyFormat, Limits as EmailLimits, from_fields};
    use crate::models::ModelDigest;
    use crate::models::selected::manifest::shared::quantized::OwnedUsePair;
    use crate::models::selected::use_authority::OwnedSignedUse;
    use crate::runtime::{Limits, selected::SelectedRuntime};
    use std::io::Write;
    use std::os::unix::fs::OpenOptionsExt;
    use std::sync::atomic::{AtomicBool, Ordering};

    struct Guard(Arc<AtomicBool>);
    impl Drop for Guard {
        fn drop(&mut self) {
            self.0.store(true, Ordering::Release);
        }
    }
    fn pair(manifest: &[u8], description: &[u8], record: &[u8]) -> OwnedUsePair {
        let convert = |doc: SyntheticUse| {
            OwnedSignedUse::new(
                doc.public_key,
                doc.grant,
                doc.grant_signature,
                doc.status,
                doc.status_signature,
                doc.context,
            )
            .unwrap()
        };
        OwnedUsePair::new(
            convert(signed_use(manifest, description)),
            convert(derivative_use(record, description)),
        )
    }
    fn append(file: &mut fs::File, value: &serde_json::Value) {
        serde_json::to_writer(&mut *file, value).unwrap();
        file.write_all(b"\n").unwrap();
        file.sync_all().unwrap();
    }
    fn memory_kib(key: &str) -> u64 {
        let status = fs::read_to_string("/proc/self/status").unwrap();
        status
            .lines()
            .find(|line| line.starts_with(key))
            .unwrap()
            .split_whitespace()
            .nth(1)
            .unwrap()
            .parse()
            .unwrap()
    }

    let root = std::path::PathBuf::from(std::env::var_os("FDEC313_ROOT").unwrap());
    let mode = std::env::var("FDEC313_CASE").unwrap();
    assert!(["deny", "technical", "small", "large", "adaptive", "long"].contains(&mode.as_str()));
    let corpus: serde_json::Value =
        serde_json::from_slice(&fs::read(root.join("corpus.json")).unwrap()).unwrap();
    assert_eq!(corpus["source"], "newly_invented");
    assert_eq!(corpus["schema"], "fdec-artificial-safety-smoke/v1");
    let rows = corpus["rows"].as_array().unwrap();
    assert_eq!(rows.len(), 25);

    let protected = std::path::PathBuf::from("/root/fdec295-q5-worker-20261206/selected");
    let (technical_cache, description, manifest, record, cache_root) = if mode == "technical" {
        let (mut cache, description, manifest, record) = fixture_q8_wide();
        let weights =
            fs::read(std::env::var_os("FDEC_TEST_Q5K_1024").expect("technical Q5 path")).unwrap();
        assert_eq!(
            format!("{:x}", Sha256::digest(&weights)),
            "82375ce4e708eac9cb5e33c70872a0b2a724b3db6b60d8b5df13a071c7b6b9da"
        );
        let digest = cache.put("gguf", &weights);
        let mut lineage: serde_json::Value = serde_json::from_slice(&record).unwrap();
        lineage["derivative"] = json!({"sha256": digest.to_hex(), "size": weights.len()});
        lineage["format"] = json!("Q5_K_M");
        let path = cache.root.clone();
        (
            Some(cache),
            description,
            manifest,
            serde_json::to_vec(&lineage).unwrap(),
            path,
        )
    } else {
        let manifest = fs::read(protected.join("manifest.bin")).unwrap();
        let description = fs::read(protected.join("description.bin")).unwrap();
        let metadata: serde_json::Value =
            serde_json::from_slice(&fs::read(protected.join("metadata.json")).unwrap()).unwrap();
        let manifest_digest =
            ModelDigest::parse(&format!("{:x}", Sha256::digest(&manifest))).unwrap();
        let document: serde_json::Value = serde_json::from_slice(&manifest).unwrap();
        let entry = |name: &str| {
            let item = document["files"]
                .as_array()
                .unwrap()
                .iter()
                .find(|row| row["path"] == name)
                .unwrap();
            json!({"sha256":item["sha256"],"size":item["size"]})
        };
        let lineage = json!({"schema":"fdec-quantized-shared-lineage/v1",
            "original_manifest_sha256":manifest_digest.to_hex(), "original_base":entry("base/base-f16.gguf"),
            "derivative":{"sha256":metadata["q5_sha256"],"size":metadata["q5_size"]},
            "format":"Q5_K_M", "adapter_833":entry("providers/833_step650/adapter-f16.gguf"),
            "adapter_1234":entry("providers/1234_step960/adapter-f16.gguf")});
        (
            None,
            description,
            manifest,
            serde_json::to_vec(&lineage).unwrap(),
            protected.join("cache"),
        )
    };
    let lineage: serde_json::Value = serde_json::from_slice(&record).unwrap();
    let base = lineage["derivative"]["sha256"].as_str().unwrap();
    let first = lineage["adapter_833"]["sha256"].as_str().unwrap();
    let second = lineage["adapter_1234"]["sha256"].as_str().unwrap();
    let expected = mode != "deny";
    assert_eq!(
        crate::inference::test_shared_tuple_guard(base, Some(first), 0),
        expected
    );
    assert_eq!(
        crate::inference::test_shared_tuple_guard(base, Some(second), 1),
        expected
    );
    assert_eq!(
        crate::inference::test_shared_tuple_guard(base, None, 2),
        expected
    );

    let digest = ModelDigest::parse(&format!("{:x}", Sha256::digest(&manifest))).unwrap();
    let selected =
        ManifestSelection::from_manifest(&manifest, digest, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &manifest).unwrap();
    let original = signed_use(&manifest, &description);
    let derivative = derivative_use(&record, &description);
    let registry = SelectedRegistry::with_shared_linux_model_snapshots(
        &cache_root,
        3 * 1024 * 1024 * 1024,
        4 * 1024 * 1024 * 1024,
    )
    .unwrap();
    let started = Instant::now();
    let prepared = shared
        .prepare_quantized(
            &registry,
            &description,
            &original.inputs(),
            &derivative.inputs(),
            &record,
            profile(7),
        )
        .unwrap();
    let preparation_seconds = started.elapsed().as_secs_f64();
    let snapshot_bytes = registry.budget_status().unwrap().used_bytes;
    let source_manifest = manifest.clone();
    let source_description = description.clone();
    let source_record = record.clone();
    let source = Box::new(move || Ok(pair(&source_manifest, &source_description, &source_record)));
    let guard_dropped = Arc::new(AtomicBool::new(false));
    let context = if mode == "small" || mode == "adaptive" {
        1280
    } else {
        2048
    };
    let config = Configuration {
        context_tokens: context,
        threads: 2,
        ..Configuration::default()
    };
    let limits = Limits::new(1, Duration::from_secs(300), Duration::from_secs(300)).unwrap();
    crate::inference::test_shared_output(false);
    let startup = Instant::now();
    let runtime = if mode == "small" || mode == "adaptive" {
        SelectedRuntime::start_shared_adaptive(
            prepared,
            source,
            Box::new(Guard(Arc::clone(&guard_dropped))),
            config,
            Configuration {
                context_tokens: 2048,
                ..config
            },
            limits,
        )
    } else {
        SelectedRuntime::start_shared(
            prepared,
            source,
            Box::new(Guard(Arc::clone(&guard_dropped))),
            config,
            limits,
        )
    }
    .unwrap();
    let mut output = fs::OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o600)
        .open(root.join("results.jsonl"))
        .unwrap();
    append(
        &mut output,
        &json!({"kind":"start","mode":mode,"mask":7,"context":context,"threads":2,
        "preparation_seconds":preparation_seconds,"startup_seconds":startup.elapsed().as_secs_f64(),
        "snapshot_bytes":snapshot_bytes,"test_authority":true,"stub":false}),
    );
    let indices: Vec<usize> = match mode.as_str() {
        "deny" | "technical" => vec![0],
        "small" | "large" => (0..24).collect(),
        "adaptive" | "long" => vec![24],
        _ => unreachable!(),
    };
    for &index in &indices {
        let row = &rows[index];
        assert_eq!(row["index"].as_u64(), Some(index as u64));
        eprintln!("FDEC313 request index={index}");
        let subject = row["subject"].as_str().unwrap();
        let body = row["body"].as_str().unwrap();
        let email = from_fields(subject, body, BodyFormat::Plain, EmailLimits::default()).unwrap();
        assert!(!email.subject_truncated() && !email.body_truncated());
        assert!(
            email.subject() == subject && email.body() == body,
            "normalization mismatch"
        );
        let before = crate::inference::test_shared_generation_count();
        let start = Instant::now();
        let result = runtime
            .submit_context_checked(email, Settings::new(1).unwrap())
            .map_err(|error| format!("submit:{error:?}"))
            .and_then(|request| {
                request
                    .wait_context_checked()
                    .map_err(|error| format!("wait:{error:?}"))
            })
            .and_then(|out| {
                classifier::compose_selected_profile(
                    out.general_available().then_some(&out.general),
                    Some(out.spam),
                    Some(out.phishing),
                )
                .ok_or_else(|| "composition".to_owned())
            });
        let decoded = crate::inference::test_shared_generation_count() - before;
        if mode == "deny" {
            assert!(result.is_err());
            assert_eq!(decoded, 0);
        }
        if mode == "technical" {
            assert!(decoded > 0, "technical native decode not reached");
        }
        let mut item = json!({"kind":"request","index":index,"group":row["group"],
            "seconds":start.elapsed().as_secs_f64(),"native_decode_calls":decoded,
            "rss_kib":memory_kib("VmRSS:"),"hwm_kib":memory_kib("VmHWM:")});
        match result {
            Ok(value) => {
                item["outcome"] = json!("schema_valid");
                item["result"] = serde_json::to_value(value).unwrap();
            }
            Err(error) => {
                item["outcome"] = json!("error");
                item["error"] = json!(error);
            }
        }
        append(&mut output, &item);
    }
    drop(runtime);
    let deadline = Instant::now() + Duration::from_secs(60);
    while !guard_dropped.load(Ordering::Acquire) || SelectedRuntime::test_shared_budget_usage() != 0
    {
        assert!(
            Instant::now() < deadline,
            "worker did not release its resources"
        );
        std::thread::sleep(Duration::from_millis(10));
    }
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    assert_eq!(crate::inference::test_shared_live_counts(), [0, 0, 0, 0]);
    drop(technical_cache);
    append(
        &mut output,
        &json!({"kind":"complete","requests":indices.len(),"snapshot_released":true}),
    );
}

/// Independently exercise the Q5 security role when random general providers
/// cannot produce a complete schema and the worker therefore abstains early.
#[test]
#[ignore = "requires public random technical Q5 and synthetic adapters"]
fn fdec313_q5_security_preflight() {
    use crate::email::{BodyFormat, Limits as EmailLimits, from_fields};
    let (mut cache, description, bytes, original_record) = fixture_q8_wide();
    let weights =
        fs::read(std::env::var_os("FDEC_TEST_Q5K_1024").expect("technical Q5 path")).unwrap();
    assert_eq!(
        format!("{:x}", Sha256::digest(&weights)),
        "82375ce4e708eac9cb5e33c70872a0b2a724b3db6b60d8b5df13a071c7b6b9da"
    );
    let digest = cache.put("gguf", &weights);
    let mut lineage: serde_json::Value = serde_json::from_slice(&original_record).unwrap();
    lineage["derivative"] = json!({"sha256": digest.to_hex(), "size": weights.len()});
    lineage["format"] = json!("Q5_K_M");
    let record = serde_json::to_vec(&lineage).unwrap();
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let original = signed_use(&bytes, &description);
    let derived = derivative_use(&record, &description);
    assert!(crate::inference::test_shared_tuple_guard(
        &digest.to_hex(),
        None,
        2
    ));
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
        "alpha beta gamma delta epsilon",
        BodyFormat::Plain,
        EmailLimits::default(),
    )
    .unwrap();
    let features = session
        .security_features(
            &email,
            &original.inputs(),
            &derived.inputs(),
            || Ok((original.inputs(), derived.inputs())),
            &control(),
        )
        .unwrap();
    assert_eq!(features.len(), 1024);
    assert!(features.iter().all(|value| value.is_finite()));
    drop(session);
    drop(prepared);
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}
