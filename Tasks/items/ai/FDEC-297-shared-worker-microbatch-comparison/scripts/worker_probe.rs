// Included only in the isolated test build. No production admission is created.
#[test]
#[ignore = "requires owner-private selected Q8 and synthetic authority"]
fn fdec297_selected_q8_microbatch_probe() {
    use crate::classifier::Settings;
    use crate::email::{BodyFormat, Limits as EmailLimits, from_fields};
    use crate::models::ModelDigest;
    use crate::models::selected::manifest::shared::quantized::OwnedUsePair;
    use crate::models::selected::use_authority::OwnedSignedUse;
    use crate::runtime::{Limits, RuntimeError, selected::SelectedRuntime};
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

    let root = std::path::PathBuf::from(std::env::var_os("FDEC294_ROOT").unwrap());
    let protected = std::path::PathBuf::from("/root/fdec291-private-q8-guard-20261206");
    let mask: u8 = std::env::var("FDEC294_MASK").unwrap().parse().unwrap();
    assert!(mask <= 7);
    let manifest = fs::read(protected.join("manifest.bin")).unwrap();
    let description = fs::read(protected.join("description.bin")).unwrap();
    let metadata: serde_json::Value =
        serde_json::from_slice(&fs::read(protected.join("metadata.json")).unwrap()).unwrap();
    let corpus: serde_json::Value =
        serde_json::from_slice(&fs::read(root.join("corpus.json")).unwrap()).unwrap();
    assert_eq!(corpus["source"], "newly_invented");
    assert_eq!(corpus["schema"], "fdec-artificial-safety-smoke/v1");
    let rows = corpus["rows"].as_array().unwrap();
    assert_eq!(rows.len(), 25);
    let manifest_digest = ModelDigest::parse(&format!("{:x}", Sha256::digest(&manifest))).unwrap();
    let selected =
        ManifestSelection::from_manifest(&manifest, manifest_digest, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &manifest).unwrap();
    let document: serde_json::Value = serde_json::from_slice(&manifest).unwrap();
    let entry = |name: &str| {
        let row = document["files"]
            .as_array()
            .unwrap()
            .iter()
            .find(|row| row["path"] == name)
            .unwrap();
        json!({"sha256":row["sha256"],"size":row["size"]})
    };
    let lineage = json!({"schema":"fdec-quantized-shared-lineage/v1",
        "original_manifest_sha256":manifest_digest.to_hex(),
        "original_base":entry("base/base-f16.gguf"),
        "derivative":{"sha256":metadata["q8_sha256"],"size":metadata["q8_size"]},
        "format":"Q8_0", "adapter_833":entry("providers/833_step650/adapter-f16.gguf"),
        "adapter_1234":entry("providers/1234_step960/adapter-f16.gguf")});
    let base_identity = metadata["q8_sha256"].as_str().unwrap();
    let adapter_833 = lineage["adapter_833"]["sha256"].as_str().unwrap();
    let adapter_1234 = lineage["adapter_1234"]["sha256"].as_str().unwrap();
    let tuples = [
        crate::inference::test_shared_tuple_guard(base_identity, Some(adapter_833), 0),
        crate::inference::test_shared_tuple_guard(base_identity, Some(adapter_1234), 1),
        crate::inference::test_shared_tuple_guard(base_identity, None, 2),
    ];
    assert!(
        tuples == if mask == 0 { [false; 3] } else { [true; 3] },
        "guard tuple qualification mismatch"
    );
    let record = serde_json::to_vec(&lineage).unwrap();
    let original = signed_use(&manifest, &description);
    let derivative = derivative_use(&record, &description);
    let registry = SelectedRegistry::with_shared_linux_model_snapshots(
        &protected.join("cache"),
        3 * 1024 * 1024 * 1024,
        4 * 1024 * 1024 * 1024,
    )
    .unwrap();
    let mode = if mask == 0 {
        "default".to_owned()
    } else {
        format!("profile-{mask}")
    };
    let mut output = fs::OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o600)
        .open(root.join(format!("{mode}.jsonl")))
        .unwrap();
    let started = Instant::now();
    let effective = if mask == 0 { 7 } else { mask };
    let prepared = shared
        .prepare_quantized(
            &registry,
            &description,
            &original.inputs(),
            &derivative.inputs(),
            &record,
            profile(effective),
        )
        .unwrap();
    let preparation_seconds = started.elapsed().as_secs_f64();
    let snapshot_bytes = registry.budget_status().unwrap().used_bytes;
    let source_manifest = manifest.clone();
    let source_description = description.clone();
    let source_record = record.clone();
    let source = Box::new(move || Ok(pair(&source_manifest, &source_description, &source_record)));
    let guard_dropped = Arc::new(AtomicBool::new(false));
    let config = Configuration {
        context_tokens: 2048,
        threads: 2,
        ..Configuration::default()
    };
    let limits = Limits::new(1, Duration::from_secs(300), Duration::from_secs(300)).unwrap();
    crate::inference::test_shared_output(false);
    let startup = Instant::now();
    let runtime = SelectedRuntime::start_shared(
        prepared,
        source,
        Box::new(Guard(Arc::clone(&guard_dropped))),
        config,
        limits,
    )
    .unwrap();
    append(
        &mut output,
        &json!({"kind":"start","mode":mode,"mask":effective,
        "preparation_seconds":preparation_seconds,"startup_seconds":startup.elapsed().as_secs_f64(),
        "snapshot_bytes":snapshot_bytes,"context":2048,"threads":2,"test_authority":true,"stub":false}),
    );
    let count = if mask == 0 { 1 } else { rows.len() };
    for (index, row) in rows.iter().take(count).enumerate() {
        assert_eq!(row["index"].as_u64(), Some(index as u64));
        eprintln!("FDEC297 request index={index}");
        let subject = row["subject"].as_str().unwrap();
        let body = row["body"].as_str().unwrap();
        let prepared =
            from_fields(subject, body, BodyFormat::Plain, EmailLimits::default()).unwrap();
        assert!(!prepared.subject_truncated() && !prepared.body_truncated());
        assert!(
            prepared.subject() == subject && prepared.body() == body,
            "normalization mismatch"
        );
        let before = crate::inference::test_shared_generation_count();
        let start = Instant::now();
        let result = runtime
            .submit(prepared, Settings::new(1).unwrap())
            .and_then(|request| request.wait_classification());
        let decoded = crate::inference::test_shared_generation_count() - before;
        if mask == 0 {
            assert!(matches!(result, Err(RuntimeError::ClassificationFailed)));
            assert_eq!(decoded, 0);
        }
        let mut row_result = json!({"kind":"request","index":index,"group":row["group"],
            "seconds":start.elapsed().as_secs_f64(),"native_decode_calls":decoded});
        match result {
            Ok(value) => {
                row_result["outcome"] = json!("schema_valid");
                row_result["result"] = serde_json::to_value(value).unwrap();
            }
            Err(error) => {
                row_result["outcome"] = json!("error");
                row_result["error"] = json!(format!("{error:?}"));
            }
        }
        append(&mut output, &row_result);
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
    let released = registry.budget_status().unwrap().used_bytes;
    assert_eq!(released, 0);
    assert_eq!(crate::inference::test_shared_live_counts(), [0, 0, 0, 0]);
    append(
        &mut output,
        &json!({"kind":"complete","requests":count,"snapshot_released":true}),
    );
}
