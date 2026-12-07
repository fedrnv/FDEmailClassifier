use super::*;
use crate::classifier::Settings;
use crate::email::{BodyFormat, Limits as EmailLimits, from_fields};
use crate::models::selected::manifest::shared::quantized::OwnedUsePair;
use crate::models::selected::use_authority::OwnedSignedUse;
use crate::runtime::{Limits, RuntimeError, selected::SelectedRuntime};
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
mod bound_tests;

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
mod recheck_tests;

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
mod host_tests;

type Source = Box<dyn FnMut() -> Result<OwnedUsePair, RegistryError> + Send>;

fn observation(
    bytes: &[u8],
    description: &[u8],
    record: &[u8],
    revoke: Option<&str>,
) -> OwnedUsePair {
    let mut original = signed_use(bytes, description);
    let mut derivative = derivative_use(record, description);
    if let Some(grant) = revoke {
        set_revoked(&mut original, &mut derivative, grant);
    }
    let owned = |use_doc: SyntheticUse| {
        OwnedSignedUse::new(
            use_doc.public_key,
            use_doc.grant,
            use_doc.grant_signature,
            use_doc.status,
            use_doc.status_signature,
            use_doc.context,
        )
        .unwrap()
    };
    OwnedUsePair::new(owned(original), owned(derivative))
}

fn observation_with_clock(
    bytes: &[u8],
    description: &[u8],
    record: &[u8],
    now: u64,
    floor: u64,
) -> OwnedUsePair {
    let mut original = signed_use(bytes, description);
    let mut derivative = derivative_use(record, description);
    original.context.now_utc_seconds = now;
    derivative.context.now_utc_seconds = now;
    original.context.minimum_status_revision = floor;
    derivative.context.minimum_status_revision = floor;
    let owned = |use_doc: SyntheticUse| {
        OwnedSignedUse::new(
            use_doc.public_key,
            use_doc.grant,
            use_doc.grant_signature,
            use_doc.status,
            use_doc.status_signature,
            use_doc.context,
        )
        .unwrap()
    };
    OwnedUsePair::new(owned(original), owned(derivative))
}

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
fn observation_with_advanced_status(
    bytes: &[u8],
    description: &[u8],
    record: &[u8],
) -> OwnedUsePair {
    let mut original = signed_use(bytes, description);
    let mut derivative = derivative_use(record, description);
    original.replace_status(6, false);
    derivative.replace_status(6, false);
    let owned = |use_doc: SyntheticUse| {
        OwnedSignedUse::new(
            use_doc.public_key,
            use_doc.grant,
            use_doc.grant_signature,
            use_doc.status,
            use_doc.status_signature,
            use_doc.context,
        )
        .unwrap()
    };
    OwnedUsePair::new(owned(original), owned(derivative))
}

struct DropProbe {
    registry: Arc<SelectedRegistry>,
    dropped: Arc<AtomicBool>,
    snapshots_released: Arc<AtomicBool>,
}
impl Drop for DropProbe {
    fn drop(&mut self) {
        self.snapshots_released.store(
            self.registry.budget_status().unwrap().used_bytes == 0,
            Ordering::SeqCst,
        );
        self.dropped.store(true, Ordering::SeqCst);
    }
}

fn wait_for(flag: &AtomicBool) {
    let deadline = Instant::now() + Duration::from_secs(10);
    while !flag.load(Ordering::Acquire) {
        assert!(Instant::now() < deadline, "worker did not finish");
        std::thread::sleep(Duration::from_millis(5));
    }
}

fn wait_for_budget(expected: usize) {
    let deadline = Instant::now() + Duration::from_secs(10);
    while SelectedRuntime::test_shared_budget_usage() != expected {
        assert!(Instant::now() < deadline, "worker budget did not settle");
        std::thread::sleep(Duration::from_millis(5));
    }
}

fn start(
    mask: u8,
    wide: bool,
    source: impl FnOnce(Vec<u8>, Vec<u8>, Vec<u8>) -> Source,
    startup: Duration,
) -> (
    Cache,
    Arc<SelectedRegistry>,
    Arc<AtomicBool>,
    Arc<AtomicBool>,
    Result<SelectedRuntime, RuntimeError>,
) {
    start_config(
        mask,
        wide,
        source,
        startup,
        Configuration {
            context_tokens: 1024,
            ..Configuration::default()
        },
    )
}

fn start_config(
    mask: u8,
    wide: bool,
    source: impl FnOnce(Vec<u8>, Vec<u8>, Vec<u8>) -> Source,
    startup: Duration,
    config: Configuration,
) -> (
    Cache,
    Arc<SelectedRegistry>,
    Arc<AtomicBool>,
    Arc<AtomicBool>,
    Result<SelectedRuntime, RuntimeError>,
) {
    start_config_mode(
        mask,
        wide,
        source,
        startup,
        config,
        None,
        Duration::from_secs(10),
    )
}

fn start_adaptive(
    mask: u8,
    source: impl FnOnce(Vec<u8>, Vec<u8>, Vec<u8>) -> Source,
    small: u32,
    large: u32,
) -> (
    Cache,
    Arc<SelectedRegistry>,
    Arc<AtomicBool>,
    Arc<AtomicBool>,
    Result<SelectedRuntime, RuntimeError>,
) {
    start_config_mode(
        mask,
        true,
        source,
        Duration::from_secs(60),
        Configuration {
            context_tokens: small,
            ..Configuration::default()
        },
        Some(Configuration {
            context_tokens: large,
            ..Configuration::default()
        }),
        Duration::from_secs(120),
    )
}

fn start_config_mode(
    mask: u8,
    wide: bool,
    source: impl FnOnce(Vec<u8>, Vec<u8>, Vec<u8>) -> Source,
    startup: Duration,
    config: Configuration,
    large: Option<Configuration>,
    request_timeout: Duration,
) -> (
    Cache,
    Arc<SelectedRegistry>,
    Arc<AtomicBool>,
    Arc<AtomicBool>,
    Result<SelectedRuntime, RuntimeError>,
) {
    let (cache, description, bytes, record) = if wide {
        fixture_q8_wide()
    } else {
        fixture_q8(false)
    };
    let selected =
        ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und").unwrap();
    let shared = SharedSelection::from_selection(&selected, &bytes).unwrap();
    let original = signed_use(&bytes, &description);
    let derived = derivative_use(&record, &description);
    let (max, budget) = if wide {
        (256 * 1024 * 1024, 512 * 1024 * 1024)
    } else {
        (MAX_FILE, BUDGET)
    };
    let registry = Arc::new(
        SelectedRegistry::with_shared_linux_model_snapshots(&cache.root, max, budget).unwrap(),
    );
    let prepared = shared
        .prepare_quantized(
            &registry,
            &description,
            &original.inputs(),
            &derived.inputs(),
            &record,
            profile(mask),
        )
        .unwrap();
    let dropped = Arc::new(AtomicBool::new(false));
    let released = Arc::new(AtomicBool::new(false));
    let guard = DropProbe {
        registry: Arc::clone(&registry),
        dropped: Arc::clone(&dropped),
        snapshots_released: Arc::clone(&released),
    };
    let limits = Limits::new(1, request_timeout, startup).unwrap();
    let observations = source(bytes, description, record);
    let result = if let Some(large) = large {
        SelectedRuntime::start_shared_adaptive(
            prepared,
            observations,
            Box::new(guard),
            config,
            large,
            limits,
        )
    } else {
        SelectedRuntime::start_shared(prepared, observations, Box::new(guard), config, limits)
    };
    (cache, registry, dropped, released, result)
}

fn good_source(bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>) -> Source {
    Box::new(move || Ok(observation(&bytes, &description, &record, None)))
}
fn input(body: &str) -> crate::email::PreparedEmail {
    from_fields("fixture", body, BodyFormat::Plain, EmailLimits::default()).unwrap()
}

#[cfg(feature = "synthetic-fixtures")]
#[test]
#[ignore = "requires technical Q8 fixtures and synthetic adapters"]
fn shared_worker_identity_mismatch_after_open_prevents_ready() {
    SelectedRuntime::test_forge_identity_at(1);
    let (_cache, registry, dropped, released, result) =
        start(1, false, good_source, Duration::from_secs(60));
    assert_eq!(SelectedRuntime::test_identity_pending(), 0);
    SelectedRuntime::test_forge_identity_at(0);
    assert!(matches!(result, Err(RuntimeError::Unavailable)));
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_identity_accepts_status_advance_between_requests() {
    struct Reset;
    impl Drop for Reset {
        fn drop(&mut self) {
            crate::inference::test_shared_output(false);
        }
    }
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    let advanced = Arc::new(AtomicBool::new(false));
    let source = {
        let advanced = Arc::clone(&advanced);
        move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
            Box::new(move || {
                Ok(if advanced.load(Ordering::Acquire) {
                    observation_with_advanced_status(&bytes, &description, &record)
                } else {
                    observation(&bytes, &description, &record, None)
                })
            })
        }
    };
    let (_cache, registry, dropped, released, result) =
        start(1, true, source, Duration::from_secs(60));
    let runtime = result.unwrap();
    runtime
        .submit(input("alpha"), Settings::new(1).unwrap())
        .unwrap()
        .wait()
        .unwrap();
    advanced.store(true, Ordering::Release);
    runtime
        .submit(input("beta"), Settings::new(1).unwrap())
        .unwrap()
        .wait()
        .unwrap();
    drop(runtime);
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_identity_mismatch_suppresses_every_profile_and_adaptive_result() {
    use crate::runtime::selected::SharedRequestError;
    struct Reset;
    impl Drop for Reset {
        fn drop(&mut self) {
            SelectedRuntime::test_forge_identity_at(0);
            crate::inference::test_shared_output(false);
        }
    }
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    for mask in 1..8 {
        let (_cache, registry, dropped, released, result) =
            start(mask, true, good_source, Duration::from_secs(60));
        let runtime = result.unwrap();
        SelectedRuntime::test_forge_identity_at(1);
        assert!(matches!(
            runtime
                .submit(input("alpha beta"), Settings::new(1).unwrap())
                .unwrap()
                .wait(),
            Err(RuntimeError::ClassificationFailed)
        ));
        assert_eq!(SelectedRuntime::test_identity_pending(), 0);
        drop(runtime);
        wait_for(&dropped);
        wait_for_budget(0);
        assert!(released.load(Ordering::Acquire));
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
    // Larger open before/after, large-result final check, and small restore
    // before/after. Each fault corrupts a retained identity before its actual
    // comparison rather than manufacturing a context-limit error.
    for check in 1..=5 {
        let (_cache, registry, dropped, released, result) =
            start_adaptive(1, good_source, 1024, 2048);
        let runtime = result.unwrap();
        SelectedRuntime::test_forge_identity_at(check);
        let result = runtime
            .submit_context_checked(input(&"alpha ".repeat(1400)), Settings::new(1).unwrap())
            .unwrap()
            .wait_context_checked();
        assert_eq!(SelectedRuntime::test_identity_pending(), 0);
        assert!(matches!(
            result,
            Err(SharedRequestError::Runtime(
                RuntimeError::ClassificationFailed
            ))
        ));
        drop(runtime);
        wait_for(&dropped);
        wait_for_budget(0);
        assert!(released.load(Ordering::Acquire));
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_identity_rejects_both_revocations_at_boundaries() {
    use crate::runtime::selected::SharedRequestError;
    struct Reset;
    impl Drop for Reset {
        fn drop(&mut self) {
            crate::inference::test_shared_output(false);
        }
    }
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    // Revoked at startup, startup after open, large open before/after, large-result final check,
    // and small restore before/after, for the one-provider adaptive route.
    for grant in ["a", "b"] {
        for fail_at in [0, 1, 3, 4, 7, 8, 9] {
            let calls = Arc::new(AtomicUsize::new(0));
            let reached = Arc::new(AtomicBool::new(false));
            let source = {
                let calls = Arc::clone(&calls);
                let reached = Arc::clone(&reached);
                move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
                    Box::new(move || {
                        let call = calls.fetch_add(1, Ordering::SeqCst);
                        if call == fail_at {
                            reached.store(true, Ordering::SeqCst);
                        }
                        Ok(observation(
                            &bytes,
                            &description,
                            &record,
                            (call == fail_at).then_some(grant),
                        ))
                    })
                }
            };
            let (_cache, registry, dropped, released, result) =
                start_adaptive(1, source, 1024, 2048);
            if fail_at <= 1 {
                assert!(matches!(result, Err(RuntimeError::Unavailable)));
            } else {
                let runtime = result.unwrap();
                let result = runtime
                    .submit_context_checked(
                        input(&"alpha ".repeat(1400)),
                        Settings::new(1).unwrap(),
                    )
                    .unwrap()
                    .wait_context_checked();
                assert!(matches!(
                    result,
                    Err(SharedRequestError::Runtime(
                        RuntimeError::ClassificationFailed
                    ))
                ));
                drop(runtime);
            }
            assert!(
                reached.load(Ordering::Acquire),
                "revocation boundary was not reached"
            );
            wait_for(&dropped);
            wait_for_budget(0);
            assert!(released.load(Ordering::Acquire));
            assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
        }
    }
}

#[test]
#[ignore = "requires technical Q8 fixtures and synthetic adapters"]
fn shared_worker_rejects_changed_startup_and_releases_in_order() {
    let source = |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
        let mut count = 0;
        Box::new(move || {
            let current = count;
            count += 1;
            Ok(observation(
                &bytes,
                &description,
                &record,
                (current == 1).then_some("c"),
            ))
        })
    };
    let (_cache, registry, dropped, released, result) =
        start(1, false, source, Duration::from_secs(60));
    assert!(matches!(result, Err(RuntimeError::Unavailable)));
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);

    let gpu = Configuration {
        device: Device::Gpu,
        ..Configuration::default()
    };
    let (_cache, registry, dropped, released, result) =
        start_config(1, false, good_source, Duration::from_secs(60), gpu);
    assert!(matches!(result, Err(RuntimeError::Unavailable)));
    assert!(dropped.load(Ordering::Acquire));
    assert!(released.load(Ordering::Acquire));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[test]
#[ignore = "requires technical Q8 fixtures and synthetic adapters"]
fn shared_worker_rejects_contexts_that_cannot_generate() {
    for mask in [1, 2, 3, 5, 6, 7] {
        for context_tokens in [511, 512, 1023] {
            let config = Configuration {
                context_tokens,
                ..Configuration::default()
            };
            let (_cache, registry, dropped, released, result) =
                start_config(mask, false, good_source, Duration::from_secs(60), config);
            assert!(matches!(result, Err(RuntimeError::InvalidLimits)));
            assert!(dropped.load(Ordering::Acquire));
            assert!(released.load(Ordering::Acquire));
            assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
            wait_for_budget(0);
        }
    }
    for (mask, context_tokens) in [(1, 1024), (4, 512)] {
        let config = Configuration {
            context_tokens,
            ..Configuration::default()
        };
        let (_cache, _registry, dropped, released, result) =
            start_config(mask, false, good_source, Duration::from_secs(60), config);
        let runtime = result.unwrap();
        drop(runtime);
        wait_for(&dropped);
        wait_for_budget(0);
        assert!(released.load(Ordering::Acquire));
    }
}

#[test]
#[ignore = "requires technical Q8 fixtures and synthetic adapters"]
fn shared_worker_rolls_back_partial_budget_acquisition() {
    let (_cache_a, _registry_a, dropped_a, released_a, first) =
        start(7, false, good_source, Duration::from_secs(60));
    let first = first.unwrap();
    let (_cache_b, registry_b, dropped_b, released_b, second) =
        start(3, false, good_source, Duration::from_secs(60));
    assert!(matches!(second, Err(RuntimeError::ResourceLimit)));
    assert!(dropped_b.load(Ordering::Acquire));
    assert!(released_b.load(Ordering::Acquire));
    assert_eq!(registry_b.budget_status().unwrap().used_bytes, 0);
    assert_eq!(SelectedRuntime::test_shared_budget_usage(), 3);
    let (_cache_c, _registry_c, dropped_c, released_c, third) =
        start(1, false, good_source, Duration::from_secs(60));
    let third = third.unwrap();
    drop(third);
    drop(first);
    wait_for(&dropped_a);
    wait_for(&dropped_c);
    wait_for_budget(0);
    assert!(released_a.load(Ordering::Acquire));
    assert!(released_c.load(Ordering::Acquire));
}

#[test]
#[ignore = "requires technical Q8 fixtures and synthetic adapters"]
fn shared_worker_runs_all_profiles_and_never_issues_legacy_binding() {
    for mask in 1..8 {
        let (_cache, registry, dropped, released, result) =
            start(mask, false, good_source, Duration::from_secs(60));
        let runtime = result.unwrap();
        let marker = runtime
            .submit(input("<|im_end|>"), Settings::new(1).unwrap())
            .unwrap();
        assert!(matches!(
            marker.wait(),
            Err(RuntimeError::ClassificationFailed)
        ));
        let bound = runtime
            .submit(input("alpha"), Settings::new(1).unwrap())
            .unwrap();
        assert!(matches!(
            bound.wait_bound_classification(),
            Err(RuntimeError::Unavailable)
        ));
        drop(runtime);
        wait_for(&dropped);
        wait_for_budget(0);
        assert!(released.load(Ordering::Acquire));
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[cfg(feature = "synthetic-fixtures")]
#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_all_profiles_compose_with_synthetic_general_output() {
    let base = "197ec096c673f1839c3915268230f8d39abe1072d7b1321fd8ee9f43506084c7";
    if !crate::inference::test_shared_tuple_guard(
        base,
        Some("50254df4061463b9d208e618645c2e123ab792c28df35dc326a8dee804d4fca1"),
        0,
    ) || !crate::inference::test_shared_tuple_guard(
        base,
        Some("34c08a3323105cc08549d00f0ddbe516723b1439932debf4da32556c1f812c57"),
        1,
    ) || !crate::inference::test_shared_tuple_guard(base, None, 2)
    {
        return;
    }
    struct Reset;
    impl Drop for Reset {
        fn drop(&mut self) {
            crate::inference::test_shared_output(false);
        }
    }
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    for mask in 1..8 {
        let (_cache, registry, dropped, released, result) =
            start(mask, true, good_source, Duration::from_secs(60));
        let runtime = result.unwrap();
        let outcome = runtime
            .submit(input("alpha beta"), Settings::new(1).unwrap())
            .unwrap()
            .wait()
            .unwrap();
        assert_eq!(outcome.general_available(), mask & 3 != 0);
        if mask & 3 != 0 {
            assert_eq!(outcome.general.priority(), crate::schema::Priority::High);
        }
        if mask & 4 != 0 {
            assert_eq!(outcome.spam, crate::schema::calibration::Decision::Flagged);
            assert_eq!(
                outcome.phishing,
                crate::schema::calibration::Decision::Clear
            );
        } else {
            assert_eq!(
                outcome.spam,
                crate::schema::calibration::Decision::Abstained(
                    crate::schema::calibration::Abstention::Unsupported
                )
            );
        }
        drop(runtime);
        wait_for(&dropped);
        wait_for_budget(0);
        assert!(released.load(Ordering::Acquire));
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[cfg(feature = "synthetic-fixtures")]
#[test]
#[ignore = "requires qualified technical Q8 and synthetic adapters"]
fn shared_worker_enters_native_general_decode_and_cancels() {
    let base = "fef9f0a2b865716c7de99bd0b9742cbfebaf0339a57b9974fc5dff91596ae330";
    if !crate::inference::test_shared_tuple_guard(
        base,
        Some("17cf25ee018168a3db7ea4b8d0fb0db45963840a901e9f59037beb03b51234c3"),
        0,
    ) {
        return;
    }
    crate::inference::test_shared_output(false);
    let (_cache, _registry, dropped, released, result) =
        start(1, false, good_source, Duration::from_secs(60));
    let runtime = result.unwrap();
    let before = crate::inference::test_shared_generation_count();
    let request = runtime
        .submit(input("alpha beta"), Settings::new(1).unwrap())
        .unwrap();
    let deadline = Instant::now() + Duration::from_secs(10);
    while crate::inference::test_shared_generation_count() == before {
        assert!(Instant::now() < deadline, "native decode was not entered");
        std::thread::sleep(Duration::from_millis(5));
    }
    request.cancel();
    assert!(matches!(request.wait(), Err(RuntimeError::Cancelled)));
    drop(runtime);
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
}

#[cfg(feature = "synthetic-fixtures")]
#[test]
#[ignore = "requires qualified technical Q8 and synthetic adapters"]
fn shared_worker_long_prompt_does_not_enter_decode_without_space() {
    let base = "fef9f0a2b865716c7de99bd0b9742cbfebaf0339a57b9974fc5dff91596ae330";
    if !crate::inference::test_shared_tuple_guard(
        base,
        Some("17cf25ee018168a3db7ea4b8d0fb0db45963840a901e9f59037beb03b51234c3"),
        0,
    ) {
        return;
    }
    crate::inference::test_shared_output(false);
    let (_cache, _registry, dropped, released, result) =
        start(1, false, good_source, Duration::from_secs(60));
    let runtime = result.unwrap();
    let before = crate::inference::test_shared_generation_count();
    let request = runtime
        .submit(input(&"alpha ".repeat(600)), Settings::new(1).unwrap())
        .unwrap();
    assert!(matches!(
        request.wait(),
        Err(RuntimeError::ClassificationFailed)
    ));
    assert_eq!(crate::inference::test_shared_generation_count(), before);
    drop(runtime);
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
}

#[test]
#[ignore = "requires 1024-wide technical Q8 and synthetic adapters"]
fn shared_worker_security_and_fresh_observations() {
    let qualified = crate::inference::test_shared_tuple_guard(
        "197ec096c673f1839c3915268230f8d39abe1072d7b1321fd8ee9f43506084c7",
        None,
        2,
    );
    for fail_at in [None, Some(3), Some(4)] {
        let source = move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
            let mut index = 0;
            Box::new(move || {
                let current = index;
                index += 1;
                Ok(observation(
                    &bytes,
                    &description,
                    &record,
                    (Some(current) == fail_at).then_some("a"),
                ))
            })
        };
        let (_cache, registry, dropped, released, result) =
            start(4, true, source, Duration::from_secs(60));
        let runtime = result.unwrap();
        let request = runtime
            .submit(input("alpha beta"), Settings::new(1).unwrap())
            .unwrap();
        let result = request.wait();
        if qualified && fail_at.is_none() {
            let result = result.unwrap();
            assert!(!result.general_available());
            assert_eq!(result.spam, crate::schema::calibration::Decision::Flagged);
            assert_eq!(result.phishing, crate::schema::calibration::Decision::Clear);
        } else {
            assert!(matches!(result, Err(RuntimeError::ClassificationFailed)));
        }
        drop(runtime);
        wait_for(&dropped);
        wait_for_budget(0);
        assert!(released.load(Ordering::Acquire));
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[test]
#[ignore = "requires technical Q8 fixtures and synthetic adapters"]
fn shared_worker_timeout_retains_snapshots_and_guard_until_thread_exits() {
    let entered = Arc::new(AtomicBool::new(false));
    let release = Arc::new(AtomicBool::new(false));
    let source = {
        let entered = Arc::clone(&entered);
        let release = Arc::clone(&release);
        move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
            Box::new(move || {
                entered.store(true, Ordering::Release);
                while !release.load(Ordering::Acquire) {
                    std::thread::sleep(Duration::from_millis(5));
                }
                Ok(observation(&bytes, &description, &record, None))
            })
        }
    };
    let (_cache, registry, dropped, released, result) =
        start(1, false, source, Duration::from_millis(100));
    assert!(matches!(result, Err(RuntimeError::Timeout)));
    assert!(entered.load(Ordering::Acquire));
    assert!(!dropped.load(Ordering::Acquire));
    assert!(registry.budget_status().unwrap().used_bytes > 0);
    release.store(true, Ordering::Release);
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
}

#[test]
#[ignore = "requires technical Q8 fixtures and synthetic adapters"]
fn shared_worker_timeout_after_native_open_retains_resources() {
    let entered = Arc::new(AtomicBool::new(false));
    let release = Arc::new(AtomicBool::new(false));
    let source = {
        let entered = Arc::clone(&entered);
        let release = Arc::clone(&release);
        move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
            let calls = AtomicUsize::new(0);
            Box::new(move || {
                if calls.fetch_add(1, Ordering::SeqCst) == 1 {
                    entered.store(true, Ordering::Release);
                    while !release.load(Ordering::Acquire) {
                        std::thread::sleep(Duration::from_millis(5));
                    }
                }
                Ok(observation(&bytes, &description, &record, None))
            })
        }
    };
    let (_cache, registry, dropped, released, result) =
        start(1, false, source, Duration::from_secs(2));
    assert!(matches!(result, Err(RuntimeError::Timeout)));
    assert!(entered.load(Ordering::Acquire));
    assert!(!dropped.load(Ordering::Acquire));
    assert!(registry.budget_status().unwrap().used_bytes > 0);
    assert!(SelectedRuntime::test_shared_budget_usage() > 0);
    #[cfg(feature = "synthetic-fixtures")]
    assert!(
        crate::inference::test_shared_live_counts()
            .iter()
            .any(|count| *count > 0)
    );
    release.store(true, Ordering::Release);
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
    #[cfg(feature = "synthetic-fixtures")]
    assert_eq!(crate::inference::test_shared_live_counts(), [0, 0, 0, 0]);
}

#[test]
#[ignore = "requires technical Q8 fixtures and synthetic adapters"]
fn shared_worker_queue_and_cancellation_remain_bounded() {
    let entered = Arc::new(AtomicBool::new(false));
    let release = Arc::new(AtomicBool::new(false));
    let source = {
        let entered = Arc::clone(&entered);
        let release = Arc::clone(&release);
        move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
            let calls = AtomicUsize::new(0);
            Box::new(move || {
                if calls.fetch_add(1, Ordering::SeqCst) == 2 {
                    entered.store(true, Ordering::Release);
                    while !release.load(Ordering::Acquire) {
                        std::thread::sleep(Duration::from_millis(5));
                    }
                }
                Ok(observation(&bytes, &description, &record, None))
            })
        }
    };
    let (_cache, _registry, dropped, released, result) =
        start(1, false, source, Duration::from_secs(60));
    let runtime = result.unwrap();
    let first = runtime
        .submit(input("alpha"), Settings::new(1).unwrap())
        .unwrap();
    wait_for(&entered);
    let second = runtime
        .submit(input("beta"), Settings::new(1).unwrap())
        .unwrap();
    assert!(matches!(
        runtime.submit(input("gamma"), Settings::new(1).unwrap()),
        Err(RuntimeError::Busy)
    ));
    first.cancel();
    release.store(true, Ordering::Release);
    assert!(matches!(first.wait(), Err(RuntimeError::Cancelled)));
    drop(second);
    drop(runtime);
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
}

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_strict_context_is_request_scoped_with_fresh_recheck() {
    use crate::runtime::selected::SharedRequestError;
    let base = "197ec096c673f1839c3915268230f8d39abe1072d7b1321fd8ee9f43506084c7";
    assert!(
        !(!crate::inference::test_shared_tuple_guard(
            base,
            Some("50254df4061463b9d208e618645c2e123ab792c28df35dc326a8dee804d4fca1"),
            0,
        ) || !crate::inference::test_shared_tuple_guard(
            base,
            Some("34c08a3323105cc08549d00f0ddbe516723b1439932debf4da32556c1f812c57"),
            1,
        ) || !crate::inference::test_shared_tuple_guard(base, None, 2)),
        "required synthetic tuple guard must be enabled"
    );
    struct Reset;
    impl Drop for Reset {
        fn drop(&mut self) {
            crate::inference::test_shared_output(false);
        }
    }
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    for mask in [1, 2, 4, 7] {
        let (_cache, registry, dropped, released, result) =
            start(mask, true, good_source, Duration::from_secs(60));
        let runtime = result.unwrap();
        let long = "alpha ".repeat(2000);
        let strict = runtime
            .submit_context_checked(input(&long), Settings::new(1).unwrap())
            .unwrap();
        assert!(matches!(
            strict.wait_context_checked(),
            Err(SharedRequestError::NativeContextLimit)
        ));
        let legacy = runtime
            .submit(input(&long), Settings::new(1).unwrap())
            .unwrap();
        assert!(matches!(
            legacy.wait(),
            Err(RuntimeError::ClassificationFailed)
        ));
        // This checks recovery with a good source; invalidation is verified separately.
        let short = runtime
            .submit_context_checked(input("alpha beta"), Settings::new(1).unwrap())
            .unwrap();
        assert!(short.wait_context_checked().is_ok());
        drop(runtime);
        wait_for(&dropped);
        wait_for_budget(0);
        assert!(released.load(Ordering::Acquire));
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_strict_and_legacy_queue_keep_errors_and_authority_separate() {
    use crate::runtime::selected::SharedRequestError;
    struct Reset;
    impl Drop for Reset {
        fn drop(&mut self) {
            crate::inference::test_shared_output(false);
        }
    }
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    let entered = Arc::new(AtomicBool::new(false));
    let release = Arc::new(AtomicBool::new(false));
    let source = {
        let entered = Arc::clone(&entered);
        let release = Arc::clone(&release);
        move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
            let calls = AtomicUsize::new(0);
            Box::new(move || {
                let call = calls.fetch_add(1, Ordering::SeqCst);
                if call == 2 {
                    entered.store(true, Ordering::Release);
                    while !release.load(Ordering::Acquire) {
                        std::thread::sleep(Duration::from_millis(5));
                    }
                }
                Ok(observation(
                    &bytes,
                    &description,
                    &record,
                    (call == 4).then_some("a"),
                ))
            })
        }
    };
    let (_cache, registry, dropped, released, result) =
        start(1, true, source, Duration::from_secs(60));
    let runtime = result.unwrap();
    let long = "alpha ".repeat(2000);
    let strict = runtime
        .submit_context_checked(input(&long), Settings::new(1).unwrap())
        .unwrap();
    wait_for(&entered);
    let legacy = runtime
        .submit(input(&long), Settings::new(1).unwrap())
        .unwrap();
    release.store(true, Ordering::Release);
    assert!(matches!(
        strict.wait_context_checked(),
        Err(SharedRequestError::NativeContextLimit)
    ));
    assert!(matches!(
        legacy.wait(),
        Err(RuntimeError::ClassificationFailed)
    ));
    let denied = runtime
        .submit_context_checked(input("alpha beta"), Settings::new(1).unwrap())
        .unwrap();
    assert!(matches!(
        denied.wait_context_checked(),
        Err(SharedRequestError::Runtime(
            RuntimeError::ClassificationFailed
        ))
    ));
    let recovered = runtime
        .submit_context_checked(input("alpha beta"), Settings::new(1).unwrap())
        .unwrap();
    assert!(recovered.wait_context_checked().is_ok());
    drop(runtime);
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_strict_rejects_revocation_before_and_after_each_role() {
    use crate::runtime::selected::SharedRequestError;
    struct Reset;
    impl Drop for Reset {
        fn drop(&mut self) {
            crate::inference::test_shared_output(false);
        }
    }
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    for mask in [1, 2, 4] {
        let (_cache, registry, dropped, released, result) =
            start(mask, true, good_source, Duration::from_secs(60));
        let runtime = result.unwrap();
        assert!(
            runtime
                .submit_context_checked(input("alpha beta"), Settings::new(1).unwrap())
                .unwrap()
                .wait_context_checked()
                .is_ok()
        );
        drop(runtime);
        wait_for(&dropped);
        wait_for_budget(0);
        assert!(released.load(Ordering::Acquire));
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
        for fail_at in [2, 3] {
            let calls = Arc::new(AtomicUsize::new(0));
            let source_calls = Arc::clone(&calls);
            let source = move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
                Box::new(move || {
                    let call = source_calls.fetch_add(1, Ordering::SeqCst);
                    Ok(observation(
                        &bytes,
                        &description,
                        &record,
                        (call == fail_at).then_some("a"),
                    ))
                })
            };
            let (_cache, registry, dropped, released, result) =
                start(mask, true, source, Duration::from_secs(60));
            let runtime = result.unwrap();
            let result = runtime
                .submit_context_checked(input("alpha beta"), Settings::new(1).unwrap())
                .unwrap()
                .wait_context_checked();
            assert!(matches!(
                result,
                Err(SharedRequestError::Runtime(
                    RuntimeError::ClassificationFailed
                ))
            ));
            assert_eq!(calls.load(Ordering::SeqCst), fail_at + 1);
            drop(runtime);
            wait_for(&dropped);
            wait_for_budget(0);
            assert!(released.load(Ordering::Acquire));
            assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
        }
    }
}

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_strict_context_invalidates_retained_observation() {
    use crate::inference::Configuration;
    use crate::models::selected::manifest::shared::quantized::QuantizedRunError;
    for mask in [1, 2, 4] {
        let (cache, description, bytes, record) = fixture_q8_wide();
        let selected =
            ManifestSelection::from_authenticated_manifest(&bytes, &KEY, &description, "und")
                .unwrap();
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
                profile(mask),
            )
            .unwrap();
        let long = input(&"alpha ".repeat(2000));
        let control = control();
        let mut session = prepared
            .open_native(
                &original.inputs(),
                &derived.inputs(),
                Configuration {
                    context_tokens: 1024,
                    ..Configuration::default()
                },
                &control,
            )
            .unwrap();
        let after_called = std::cell::Cell::new(false);
        let after = || {
            after_called.set(true);
            Ok((original.inputs(), derived.inputs()))
        };
        let result = if mask == 4 {
            session
                .security_decisions_strict(
                    &long,
                    &original.inputs(),
                    &derived.inputs(),
                    after,
                    &control,
                )
                .map(|_| ())
        } else {
            session
                .classify_role_strict(
                    if mask == 1 { 0 } else { 1 },
                    &long,
                    Settings::new(1).unwrap(),
                    &original.inputs(),
                    &derived.inputs(),
                    after,
                    &control,
                )
                .map(|_| ())
        };
        assert!(matches!(result, Err(QuantizedRunError::NativeContextLimit)));
        assert!(!after_called.get());
        drop(session);
        assert!(prepared.checked().is_err());
        assert!(
            prepared
                .recheck(&original.inputs(), &derived.inputs())
                .is_ok()
        );
        assert!(prepared.checked().is_ok());
        drop(prepared);
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_strict_queued_cancel_does_not_disturb_legacy() {
    use crate::runtime::selected::SharedRequestError;
    struct Reset;
    impl Drop for Reset {
        fn drop(&mut self) {
            crate::inference::test_shared_output(false);
        }
    }
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    let entered = Arc::new(AtomicBool::new(false));
    let release = Arc::new(AtomicBool::new(false));
    let source = {
        let entered = Arc::clone(&entered);
        let release = Arc::clone(&release);
        move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
            let calls = AtomicUsize::new(0);
            Box::new(move || {
                if calls.fetch_add(1, Ordering::SeqCst) == 2 {
                    entered.store(true, Ordering::Release);
                    while !release.load(Ordering::Acquire) {
                        std::thread::sleep(Duration::from_millis(5));
                    }
                }
                Ok(observation(&bytes, &description, &record, None))
            })
        }
    };
    let (_cache, registry, dropped, released, result) =
        start(1, true, source, Duration::from_secs(60));
    let runtime = result.unwrap();
    let legacy = runtime
        .submit(input("alpha beta"), Settings::new(1).unwrap())
        .unwrap();
    wait_for(&entered);
    let strict = runtime
        .submit_context_checked(input("alpha beta"), Settings::new(1).unwrap())
        .unwrap();
    strict.cancel();
    release.store(true, Ordering::Release);
    assert!(matches!(
        strict.wait_context_checked(),
        Err(SharedRequestError::Runtime(RuntimeError::Cancelled))
    ));
    assert!(legacy.wait().is_ok());
    // FIFO completion of a later request also proves the cancelled queued job
    // was drained before teardown, even if its waiter returned immediately.
    let deadline = Instant::now() + Duration::from_secs(10);
    let next = loop {
        match runtime.submit(input("alpha beta"), Settings::new(1).unwrap()) {
            Ok(request) => break request,
            Err(RuntimeError::Busy) if Instant::now() < deadline => std::thread::yield_now(),
            _ => panic!("queued worker did not recover"),
        }
    };
    assert!(next.wait().is_ok());
    drop(runtime);
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_adaptive_retries_and_restores_across_profiles() {
    struct Reset;
    impl Drop for Reset {
        fn drop(&mut self) {
            crate::inference::test_shared_output(false);
        }
    }
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    let base = "197ec096c673f1839c3915268230f8d39abe1072d7b1321fd8ee9f43506084c7";
    assert!(crate::inference::test_shared_tuple_guard(
        base,
        Some("50254df4061463b9d208e618645c2e123ab792c28df35dc326a8dee804d4fca1"),
        0
    ));
    assert!(crate::inference::test_shared_tuple_guard(
        base,
        Some("34c08a3323105cc08549d00f0ddbe516723b1439932debf4da32556c1f812c57"),
        1
    ));
    assert!(crate::inference::test_shared_tuple_guard(base, None, 2));
    let long = "alpha ".repeat(1400);
    for mask in 1..8 {
        let samples = Arc::new(std::sync::Mutex::new(Vec::new()));
        let source = {
            let samples = Arc::clone(&samples);
            move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
                Box::new(move || {
                    samples
                        .lock()
                        .unwrap()
                        .push(crate::inference::test_shared_live_counts());
                    Ok(observation(&bytes, &description, &record, None))
                })
            }
        };
        let (_cache, registry, dropped, released, result) =
            start_adaptive(mask, source, 1024, 2048);
        let runtime = result.unwrap();
        let before = samples.lock().unwrap().len();
        let short = runtime
            .submit_context_checked(input("alpha beta"), Settings::new(1).unwrap())
            .unwrap()
            .wait_context_checked()
            .unwrap();
        assert_eq!(
            samples.lock().unwrap().len() - before,
            2 * mask.count_ones() as usize + 1
        );
        assert_eq!(short.general_available(), mask & 3 != 0);
        // Ordinary submit retains legacy behavior even on an adaptive worker.
        let old = runtime
            .submit(input(&long), Settings::new(1).unwrap())
            .unwrap();
        assert!(matches!(
            old.wait(),
            Err(RuntimeError::ClassificationFailed)
        ));
        let adaptive = runtime
            .submit_context_checked(input(&long), Settings::new(1).unwrap())
            .unwrap()
            .wait_context_checked()
            .unwrap();
        let marks = samples.lock().unwrap().clone();
        assert!(marks.iter().all(|counts| counts[0] <= 1 && counts[1] <= 1));
        // Startup, larger open, and smaller restore each begin without an owner.
        assert!(marks.iter().filter(|counts| counts[0] == 0).count() >= 3);
        let before_second = marks.len();
        let again = runtime
            .submit_context_checked(input(&long), Settings::new(1).unwrap())
            .unwrap()
            .wait_context_checked()
            .unwrap();
        assert!(
            samples.lock().unwrap()[before_second..]
                .iter()
                .filter(|counts| counts[0] == 0)
                .count()
                >= 2
        );
        assert_eq!(adaptive.general.topics(), again.general.topics());
        assert_eq!(adaptive.general.priority(), again.general.priority());
        assert_eq!(adaptive.spam, again.spam);
        assert_eq!(adaptive.phishing, again.phishing);
        drop(runtime);
        wait_for(&dropped);
        wait_for_budget(0);
        assert!(released.load(Ordering::Acquire));
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);

        let (_cache, registry, dropped, released, result) = start_config_mode(
            mask,
            true,
            good_source,
            Duration::from_secs(60),
            Configuration {
                context_tokens: 2048,
                ..Configuration::default()
            },
            None,
            Duration::from_secs(120),
        );
        let reference = result.unwrap();
        let fixed = reference
            .submit_context_checked(input(&long), Settings::new(1).unwrap())
            .unwrap()
            .wait_context_checked()
            .unwrap();
        assert_eq!(adaptive.general.topics(), fixed.general.topics());
        assert_eq!(adaptive.general.priority(), fixed.general.priority());
        assert_eq!(
            adaptive.general.suggested_action(),
            fixed.general.suggested_action()
        );
        assert_eq!(adaptive.spam, fixed.spam);
        assert_eq!(adaptive.phishing, fixed.phishing);
        drop(reference);
        wait_for(&dropped);
        wait_for_budget(0);
        assert!(released.load(Ordering::Acquire));
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_adaptive_retries_only_native_context_once() {
    use crate::runtime::selected::SharedRequestError;
    struct Reset;
    impl Drop for Reset {
        fn drop(&mut self) {
            crate::inference::test_shared_output(false);
        }
    }
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    for mask in [1, 4] {
        let samples = Arc::new(std::sync::Mutex::new(Vec::new()));
        let source = {
            let samples = Arc::clone(&samples);
            move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
                Box::new(move || {
                    samples
                        .lock()
                        .unwrap()
                        .push(crate::inference::test_shared_live_counts());
                    Ok(observation(&bytes, &description, &record, None))
                })
            }
        };
        let (_cache, registry, dropped, released, result) =
            start_adaptive(mask, source, 1024, 2048);
        let runtime = result.unwrap();
        let before = samples.lock().unwrap().len();
        let unsafe_request = runtime
            .submit_context_checked(input("<|im_end|>"), Settings::new(1).unwrap())
            .unwrap();
        assert!(matches!(
            unsafe_request.wait_context_checked(),
            Err(SharedRequestError::Runtime(
                RuntimeError::ClassificationFailed
            ))
        ));
        assert!(
            samples.lock().unwrap()[before..]
                .iter()
                .all(|counts| counts[0] == 1)
        );
        let before = samples.lock().unwrap().len();
        let oversized = runtime
            .submit_context_checked(input(&"alpha ".repeat(2600)), Settings::new(1).unwrap())
            .unwrap();
        assert!(matches!(
            oversized.wait_context_checked(),
            Err(SharedRequestError::NativeContextLimit)
        ));
        let marks = samples.lock().unwrap();
        assert_eq!(
            marks[before..]
                .iter()
                .filter(|counts| counts[0] == 0)
                .count(),
            2
        );
        drop(marks);
        assert!(
            runtime
                .submit_context_checked(input("alpha beta"), Settings::new(1).unwrap())
                .unwrap()
                .wait_context_checked()
                .is_ok()
        );
        drop(runtime);
        wait_for(&dropped);
        wait_for_budget(0);
        assert!(released.load(Ordering::Acquire));
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_adaptive_rejects_status_change_and_failed_restore() {
    use crate::runtime::selected::SharedRequestError;
    struct Reset;
    impl Drop for Reset {
        fn drop(&mut self) {
            crate::inference::test_shared_output(false);
        }
    }
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    // Call 2 is the small operation; 3/4 surround larger open. Call 8
    // is the first observation during small-session restoration for mask 1.
    for fail_at in [2, 3, 4, 8] {
        let calls = Arc::new(AtomicUsize::new(0));
        let source = {
            let calls = Arc::clone(&calls);
            move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
                Box::new(move || {
                    let call = calls.fetch_add(1, Ordering::SeqCst);
                    if call == fail_at && fail_at == 8 {
                        return Err(RegistryError::Unavailable);
                    }
                    Ok(observation(
                        &bytes,
                        &description,
                        &record,
                        (call == fail_at).then_some("a"),
                    ))
                })
            }
        };
        let (_cache, registry, dropped, released, result) = start_adaptive(1, source, 1024, 2048);
        let runtime = result.unwrap();
        let result = runtime
            .submit_context_checked(input(&"alpha ".repeat(1400)), Settings::new(1).unwrap())
            .unwrap()
            .wait_context_checked();
        assert!(matches!(
            result,
            Err(SharedRequestError::Runtime(
                RuntimeError::ClassificationFailed
            ))
        ));
        assert_eq!(calls.load(Ordering::SeqCst), fail_at + 1);
        if fail_at != 2 {
            wait_for(&dropped);
            wait_for_budget(0);
        }
        drop(runtime);
        wait_for(&dropped);
        wait_for_budget(0);
        assert!(released.load(Ordering::Acquire));
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_adaptive_cancellation_retains_resources_during_reopen() {
    use crate::runtime::selected::SharedRequestError;
    struct Reset;
    impl Drop for Reset {
        fn drop(&mut self) {
            crate::inference::test_shared_output(false);
        }
    }
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    for block_at in [3, 8] {
        let entered = Arc::new(AtomicBool::new(false));
        let release = Arc::new(AtomicBool::new(false));
        let source = {
            let entered = Arc::clone(&entered);
            let release = Arc::clone(&release);
            move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
                let mut calls = 0;
                Box::new(move || {
                    let call = calls;
                    calls += 1;
                    if call == block_at {
                        entered.store(true, Ordering::Release);
                        while !release.load(Ordering::Acquire) {
                            std::thread::sleep(Duration::from_millis(5));
                        }
                    }
                    Ok(observation(&bytes, &description, &record, None))
                })
            }
        };
        let (_cache, registry, dropped, released, result) = start_adaptive(1, source, 1024, 2048);
        let runtime = result.unwrap();
        let first = runtime
            .submit_context_checked(input(&"alpha ".repeat(1400)), Settings::new(1).unwrap())
            .unwrap();
        wait_for(&entered);
        let queued = runtime
            .submit_context_checked(input("alpha beta"), Settings::new(1).unwrap())
            .unwrap();
        first.cancel();
        assert!(matches!(
            first.wait_context_checked(),
            Err(SharedRequestError::Runtime(RuntimeError::Cancelled))
        ));
        assert!(!dropped.load(Ordering::Acquire));
        assert!(SelectedRuntime::test_shared_budget_usage() > 0);
        release.store(true, Ordering::Release);
        assert!(matches!(
            queued.wait_context_checked(),
            Err(SharedRequestError::Runtime(RuntimeError::Unavailable))
        ));
        wait_for(&dropped);
        wait_for_budget(0);
        drop(runtime);
        assert!(released.load(Ordering::Acquire));
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_adaptive_deadline_retains_resources_during_reopen() {
    use crate::runtime::selected::SharedRequestError;
    let entered = Arc::new(AtomicBool::new(false));
    let release = Arc::new(AtomicBool::new(false));
    let source = {
        let entered = Arc::clone(&entered);
        let release = Arc::clone(&release);
        move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
            let mut calls = 0;
            Box::new(move || {
                let call = calls;
                calls += 1;
                if call == 3 {
                    entered.store(true, Ordering::Release);
                    while !release.load(Ordering::Acquire) {
                        std::thread::sleep(Duration::from_millis(5));
                    }
                }
                Ok(observation(&bytes, &description, &record, None))
            })
        }
    };
    let small = Configuration {
        context_tokens: 1024,
        ..Configuration::default()
    };
    let large = Configuration {
        context_tokens: 2048,
        ..Configuration::default()
    };
    let (_cache, registry, dropped, released, result) = start_config_mode(
        1,
        true,
        source,
        Duration::from_secs(60),
        small,
        Some(large),
        Duration::from_secs(5),
    );
    let runtime = result.unwrap();
    let request = runtime
        .submit_context_checked(input(&"alpha ".repeat(1400)), Settings::new(1).unwrap())
        .unwrap();
    wait_for(&entered);
    assert!(matches!(
        request.wait_context_checked(),
        Err(SharedRequestError::Runtime(RuntimeError::Timeout))
    ));
    assert!(!dropped.load(Ordering::Acquire));
    assert!(SelectedRuntime::test_shared_budget_usage() > 0);
    release.store(true, Ordering::Release);
    wait_for(&dropped);
    wait_for_budget(0);
    drop(runtime);
    assert!(released.load(Ordering::Acquire));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_adaptive_rejects_clock_and_floor_rollback() {
    use crate::runtime::selected::SharedRequestError;
    for rollback_floor in [false, true] {
        let calls = Arc::new(AtomicUsize::new(0));
        let source = {
            let calls = Arc::clone(&calls);
            move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
                Box::new(move || {
                    let call = calls.fetch_add(1, Ordering::SeqCst);
                    // Increase floor during the first operation, then roll it
                    // back at the larger-open boundary; or roll time back.
                    let (now, floor) = if rollback_floor {
                        (
                            150,
                            if call == 2 {
                                5
                            } else if call == 3 {
                                4
                            } else {
                                5
                            },
                        )
                    } else {
                        (if call == 3 { 149 } else { 150 }, 5)
                    };
                    Ok(observation_with_clock(
                        &bytes,
                        &description,
                        &record,
                        now,
                        floor,
                    ))
                })
            }
        };
        let (_cache, registry, dropped, released, result) = start_adaptive(1, source, 1024, 2048);
        let runtime = result.unwrap();
        let result = runtime
            .submit_context_checked(input(&"alpha ".repeat(1400)), Settings::new(1).unwrap())
            .unwrap()
            .wait_context_checked();
        assert!(matches!(
            result,
            Err(SharedRequestError::Runtime(
                RuntimeError::ClassificationFailed
            ))
        ));
        assert_eq!(calls.load(Ordering::SeqCst), 4);
        wait_for(&dropped);
        wait_for_budget(0);
        drop(runtime);
        assert!(released.load(Ordering::Acquire));
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_adaptive_cancel_after_native_open_releases_everything() {
    use crate::runtime::selected::SharedRequestError;
    struct Reset;
    impl Drop for Reset {
        fn drop(&mut self) {
            crate::inference::test_shared_output(false);
        }
    }
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    for inject_at in [3, 8] {
        let calls = Arc::new(AtomicUsize::new(0));
        let source = {
            let calls = Arc::clone(&calls);
            move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
                Box::new(move || {
                    let call = calls.fetch_add(1, Ordering::SeqCst);
                    if call == inject_at {
                        crate::models::selected::manifest::shared::quantized::test_cancel_after_recheck();
                    }
                    Ok(observation(&bytes, &description, &record, None))
                })
            }
        };
        let (_cache, registry, dropped, released, result) = start_adaptive(1, source, 1024, 2048);
        let runtime = result.unwrap();
        let result = runtime
            .submit_context_checked(input(&"alpha ".repeat(1400)), Settings::new(1).unwrap())
            .unwrap()
            .wait_context_checked();
        assert!(matches!(
            result,
            Err(SharedRequestError::Runtime(RuntimeError::Cancelled))
        ));
        assert_eq!(calls.load(Ordering::SeqCst), inject_at + 1);
        wait_for(&dropped);
        wait_for_budget(0);
        drop(runtime);
        assert_eq!(crate::inference::test_shared_live_counts(), [0, 0, 0, 0]);
        assert!(released.load(Ordering::Acquire));
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and FDEC301_CONTEXT"]
fn shared_worker_memory_context_case() {
    struct Reset;
    impl Drop for Reset {
        fn drop(&mut self) {
            crate::inference::test_shared_output(false);
        }
    }
    let small: u32 = std::env::var("FDEC301_CONTEXT").unwrap().parse().unwrap();
    assert!([1024, 2048].contains(&small));
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    let startup = Instant::now();
    let (_cache, registry, dropped, released, result) =
        start_adaptive(7, good_source, small, small + 1024);
    let runtime = result.unwrap();
    let startup_ms = startup.elapsed().as_millis();
    let request = Instant::now();
    assert!(
        runtime
            .submit_context_checked(input("alpha beta"), Settings::new(1).unwrap())
            .unwrap()
            .wait_context_checked()
            .is_ok()
    );
    let request_ms = request.elapsed().as_millis();
    let status = std::fs::read_to_string("/proc/self/status").unwrap();
    let read = |key: &str| -> u64 {
        status
            .lines()
            .find(|line| line.starts_with(key))
            .unwrap()
            .split_whitespace()
            .nth(1)
            .unwrap()
            .parse()
            .unwrap()
    };
    println!(
        "FDEC301_SYNTHETIC_MEMORY context={} rss_kib={} hwm_kib={} startup_ms={} request_ms={}",
        small,
        read("VmRSS:"),
        read("VmHWM:"),
        startup_ms,
        request_ms
    );
    drop(runtime);
    wait_for(&dropped);
    wait_for_budget(0);
    assert!(released.load(Ordering::Acquire));
    assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
}

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_adaptive_reopen_failure_closes_worker() {
    use crate::runtime::selected::SharedRequestError;
    struct Reset;
    impl Drop for Reset {
        fn drop(&mut self) {
            crate::inference::test_shared_output(false);
        }
    }
    crate::inference::test_shared_output(true);
    let _reset = Reset;
    for inject_at in [3, 8] {
        let calls = Arc::new(AtomicUsize::new(0));
        let source = {
            let calls = Arc::clone(&calls);
            move |bytes: Vec<u8>, description: Vec<u8>, record: Vec<u8>| -> Source {
                Box::new(move || {
                    let call = calls.fetch_add(1, Ordering::SeqCst);
                    if call == inject_at {
                        SelectedRuntime::test_fail_next_reopen();
                    }
                    Ok(observation(&bytes, &description, &record, None))
                })
            }
        };
        let (_cache, registry, dropped, released, result) = start_adaptive(1, source, 1024, 2048);
        let runtime = result.unwrap();
        let result = runtime
            .submit_context_checked(input(&"alpha ".repeat(1400)), Settings::new(1).unwrap())
            .unwrap()
            .wait_context_checked();
        assert!(matches!(
            result,
            Err(SharedRequestError::Runtime(
                RuntimeError::ClassificationFailed
            ))
        ));
        assert_eq!(calls.load(Ordering::SeqCst), inject_at + 1);
        wait_for(&dropped);
        wait_for_budget(0);
        drop(runtime);
        assert_eq!(crate::inference::test_shared_live_counts(), [0, 0, 0, 0]);
        assert!(released.load(Ordering::Acquire));
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}

#[cfg(all(feature = "synthetic-fixtures", fdec_private_shared_guard))]
#[test]
#[ignore = "requires qualified 1024-wide technical Q8 fixtures and synthetic adapters"]
fn shared_worker_adaptive_rejects_unbounded_or_nonincreasing_context() {
    for (small, large) in [(1024, 1024), (1024, 8193), (1024, 8)] {
        let (_cache, registry, dropped, released, result) =
            start_adaptive(1, good_source, small, large);
        assert!(matches!(result, Err(RuntimeError::InvalidLimits)));
        wait_for(&dropped);
        wait_for_budget(0);
        assert!(released.load(Ordering::Acquire));
        assert_eq!(registry.budget_status().unwrap().used_bytes, 0);
    }
}
