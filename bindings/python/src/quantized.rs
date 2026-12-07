//! Opt-in Linux bridge to the bounded shared quantized host contract.
//!
//! The caller remains responsible for trusted, current use observations and
//! an atomic publication fence. The worker never calls Python: its observation
//! source copies an explicitly updated Rust-owned pair under a short lock.

use super::candidate::{self, OwnedUse, Permit};
use super::quantized_clock::{TimeFence, boot_centiseconds};
use super::{ClassificationError, NativeContextLimitError, runtime_error};
use fdemailclassifier_core::{
    classifier::Settings,
    email::{self, BodyFormat, Limits as EmailLimits, PreparedEmail},
    inference::{Configuration, Device},
    models::{
        RegistryError,
        selected::{
            manifest::ManifestSelection,
            use_authority::{self, AuthenticatedStatus, StatusObserver},
        },
    },
    runtime::{
        Limits,
        selected::quantized_host_v1::{
            HostCandidate, HostReceipt, HostReceiptBoundResult, HostRegistry, HostRequest,
            HostRequestError, HostSession, HostUsePair,
        },
    },
};
use pyo3::{
    prelude::*,
    types::{PyBool, PyModule},
};
use std::{
    path::PathBuf,
    sync::{Arc, Mutex},
    time::Duration,
};

type UsePair = (OwnedUse, OwnedUse);
type SharedUses = Arc<Mutex<TimedUses>>;

struct TimedUses {
    pair: UsePair,
    fence: TimeFence,
    observed: [StatusObserver; 2],
    dirty: bool,
}

fn authenticated(use_input: &OwnedUse) -> Option<AuthenticatedStatus> {
    let input = use_input.borrowed();
    let status = use_authority::authenticate_status(
        input.issuer_public_key,
        input.context.installation_digest,
        input.status_bytes,
        input.status_signature,
    )
    .ok()?;
    Some(status)
}

fn status_matches(status: &AuthenticatedStatus, use_input: &OwnedUse) -> bool {
    let input = use_input.borrowed();
    status.digest() == input.context.status_digest
        && status.revision() >= input.context.minimum_status_revision
}

fn same_observation(pair: &UsePair) -> bool {
    let a = pair.0.borrowed();
    let b = pair.1.borrowed();
    a.issuer_public_key == b.issuer_public_key
        && a.status_bytes == b.status_bytes
        && a.status_signature == b.status_signature
        && a.context.description_digest == b.context.description_digest
        && a.context.installation_digest == b.context.installation_digest
        && a.context.status_digest == b.context.status_digest
        && a.context.minimum_status_revision == b.context.minimum_status_revision
        && a.context.now_utc_seconds == b.context.now_utc_seconds
        && a.context.maximum_status_age_seconds == b.context.maximum_status_age_seconds
        && a.context.maximum_grant_lifetime_seconds == b.context.maximum_grant_lifetime_seconds
}

fn observer(use_input: &OwnedUse, status: AuthenticatedStatus) -> Option<StatusObserver> {
    let input = use_input.borrowed();
    let mut observer =
        StatusObserver::new(*input.issuer_public_key, input.context.installation_digest).ok()?;
    observer.observe(status).ok()?;
    Some(observer)
}

impl TimedUses {
    fn new(pair: UsePair, ticks: u64) -> Option<Self> {
        if !same_observation(&pair) {
            return None;
        }
        let fence = TimeFence::new(
            [pair.0.checked_at(), pair.1.checked_at()],
            [pair.0.minimum_revision(), pair.1.minimum_revision()],
            ticks,
            std::process::id(),
        )?;
        let first_status = authenticated(&pair.0)?;
        let second_status = authenticated(&pair.1)?;
        if !status_matches(&first_status, &pair.0) || !status_matches(&second_status, &pair.1) {
            return None;
        }
        let first = observer(&pair.0, first_status)?;
        let second = observer(&pair.1, second_status)?;
        Some(Self {
            pair,
            fence,
            observed: [first, second],
            dirty: false,
        })
    }

    fn advance(&mut self, ticks: u64) -> Option<u64> {
        if self.dirty {
            return None;
        }
        for (observer, input) in self.observed.iter().zip([&self.pair.0, &self.pair.1]) {
            let latest = observer.latest()?;
            if latest.digest() != input.borrowed().context.status_digest
                || latest.revision() < input.minimum_revision()
            {
                return None;
            }
        }
        let now = self.fence.advance(ticks, std::process::id())?;
        self.pair.0.set_checked_at(now);
        self.pair.1.set_checked_at(now);
        Some(now)
    }

    fn replace(
        &mut self,
        first_input: Option<OwnedUse>,
        second_input: Option<OwnedUse>,
        ticks: Option<u64>,
    ) -> Option<()> {
        // Even when one input or the clock is invalid, record each separately
        // authenticated status. Never resume from the old pair after a failed
        // update; a complete current pair must repair the dirty state.
        self.dirty = true;
        let first = first_input.as_ref().and_then(authenticated);
        let second = second_input.as_ref().and_then(authenticated);
        let first_matches = first
            .as_ref()
            .zip(first_input.as_ref())
            .is_some_and(|(s, input)| status_matches(s, input));
        let second_matches = second
            .as_ref()
            .zip(second_input.as_ref())
            .is_some_and(|(s, input)| status_matches(s, input));
        let first_accepted = first.is_some_and(|s| self.observed[0].observe(s).is_ok());
        let second_accepted = second.is_some_and(|s| self.observed[1].observe(s).is_ok());
        if !first_matches || !second_matches || !first_accepted || !second_accepted {
            return None;
        }
        let pair = (first_input?, second_input?);
        if !same_observation(&pair) {
            return None;
        }
        self.fence.replace(
            [pair.0.checked_at(), pair.1.checked_at()],
            [pair.0.minimum_revision(), pair.1.minimum_revision()],
            ticks?,
            std::process::id(),
        )?;
        self.pair = pair;
        self.dirty = false;
        Some(())
    }
}

fn host_error(error: HostRequestError) -> PyErr {
    match error {
        HostRequestError::Runtime(error) => runtime_error(error),
        HostRequestError::NativeContextLimit => {
            NativeContextLimitError::new_err("native context limit")
        }
    }
}

// The registry and process permit outlive all snapshots and the native worker.
// Never drop inherited locks or model state in a child after fork.
struct HeldCandidate {
    candidate: Option<HostCandidate>,
    registry: Option<HostRegistry>,
    permit: Option<Permit>,
    uses: Option<SharedUses>,
    pid: u32,
}

impl Drop for HeldCandidate {
    fn drop(&mut self) {
        if self.pid != std::process::id() {
            if let Some(value) = self.candidate.take() {
                std::mem::forget(value);
            }
            if let Some(value) = self.registry.take() {
                std::mem::forget(value);
            }
            if let Some(value) = self.permit.take() {
                std::mem::forget(value);
            }
            if let Some(value) = self.uses.take() {
                std::mem::forget(value);
            }
        }
    }
}

#[pyclass(frozen, name = "QuantizedCandidate")]
pub(super) struct PythonQuantizedCandidate {
    held: Option<Mutex<Option<HeldCandidate>>>,
    pid: u32,
}

impl Drop for PythonQuantizedCandidate {
    fn drop(&mut self) {
        if self.pid != std::process::id()
            && let Some(value) = self.held.take()
        {
            std::mem::forget(value);
        }
    }
}

#[pyfunction]
#[allow(clippy::too_many_arguments)]
#[pyo3(signature = (cache_dir, max_file_bytes, total_bytes, manifest, expected_manifest_sha256,
    description, language, original, derivative, lineage, *, model_roles=None))]
pub(super) fn prepare_quantized_candidate(
    py: Python<'_>,
    cache_dir: &Bound<'_, PyAny>,
    max_file_bytes: &Bound<'_, PyAny>,
    total_bytes: &Bound<'_, PyAny>,
    manifest: &Bound<'_, PyAny>,
    expected_manifest_sha256: &Bound<'_, PyAny>,
    description: &Bound<'_, PyAny>,
    language: &Bound<'_, PyAny>,
    original: &Bound<'_, PyAny>,
    derivative: &Bound<'_, PyAny>,
    lineage: &Bound<'_, PyAny>,
    model_roles: Option<&Bound<'_, PyAny>>,
) -> PyResult<PythonQuantizedCandidate> {
    candidate::ensure_process()?;
    let profile = super::profile::parse(model_roles)?;
    let cache = candidate::text(cache_dir, 4096)?;
    let path = PathBuf::from(cache);
    if !path.is_absolute() || cache.starts_with("//") || cache.starts_with("\\\\") {
        return Err(candidate::invalid());
    }
    let max_file = candidate::number(max_file_bytes)?;
    let total = candidate::number(total_bytes)?;
    if max_file == 0 || total < max_file || total > candidate::MAX_SNAPSHOT_BYTES {
        return Err(candidate::invalid());
    }
    let max_file = usize::try_from(max_file).map_err(|_| candidate::invalid())?;
    let total = usize::try_from(total).map_err(|_| candidate::invalid())?;
    let manifest = candidate::bytes(manifest, candidate::MAX_MANIFEST_BYTES)?.to_vec();
    let expected = candidate::digest(expected_manifest_sha256)?;
    let description = candidate::bytes(description, candidate::MAX_DESCRIPTION_BYTES)?.to_vec();
    let language = candidate::text(language, 64)?.to_owned();
    let lineage = candidate::bytes(lineage, 4096)?.to_vec();
    let original = OwnedUse::parse(original)?;
    let derivative = OwnedUse::parse(derivative)?;
    let mut timed = TimedUses::new(
        (original, derivative),
        boot_centiseconds().ok_or_else(candidate::rejected)?,
    )
    .ok_or_else(candidate::invalid)?;
    timed
        .advance(boot_centiseconds().ok_or_else(candidate::rejected)?)
        .ok_or_else(candidate::rejected)?;
    let permit = Permit::acquire()?;
    let held = py
        .allow_threads(move || {
            let selection =
                ManifestSelection::from_manifest(&manifest, expected, &description, &language)?;
            let registry = HostRegistry::new(&path, max_file, total)?;
            let candidate = HostCandidate::prepare(
                &registry,
                &selection,
                &manifest,
                &description,
                &timed.pair.0.borrowed(),
                &timed.pair.1.borrowed(),
                &lineage,
                profile,
            )?;
            Ok::<_, RegistryError>(HeldCandidate {
                candidate: Some(candidate),
                registry: Some(registry),
                permit: Some(permit),
                uses: Some(Arc::new(Mutex::new(timed))),
                pid: std::process::id(),
            })
        })
        .map_err(|_| candidate::rejected())?;
    Ok(PythonQuantizedCandidate {
        held: Some(Mutex::new(Some(held))),
        pid: std::process::id(),
    })
}

#[pymethods]
impl PythonQuantizedCandidate {
    /// Consume the candidate once; set adaptive=False for a fixed context.
    #[pyo3(signature = (*, context_tokens=None, retry_context_tokens=None, adaptive=None, threads=None,
        queue_capacity=None, request_timeout_seconds=None, startup_timeout_seconds=None))]
    #[allow(clippy::too_many_arguments)]
    fn start(
        &self,
        py: Python<'_>,
        context_tokens: Option<&Bound<'_, PyAny>>,
        retry_context_tokens: Option<&Bound<'_, PyAny>>,
        adaptive: Option<&Bound<'_, PyAny>>,
        threads: Option<&Bound<'_, PyAny>>,
        queue_capacity: Option<&Bound<'_, PyAny>>,
        request_timeout_seconds: Option<&Bound<'_, PyAny>>,
        startup_timeout_seconds: Option<&Bound<'_, PyAny>>,
    ) -> PyResult<PythonQuantizedSession> {
        candidate::ensure_process()?;
        let bounded = |value: Option<&Bound<'_, PyAny>>, default| match value {
            Some(value) => candidate::number(value),
            None => Ok(default),
        };
        let context_tokens =
            u32::try_from(bounded(context_tokens, 1280)?).map_err(|_| candidate::invalid())?;
        let retry = u32::try_from(bounded(retry_context_tokens, 2048)?)
            .map_err(|_| candidate::invalid())?;
        let adaptive = match adaptive {
            None => true,
            Some(value) => value
                .downcast_exact::<PyBool>()
                .map_err(|_| candidate::invalid())?
                .is_true(),
        };
        let retry_context_tokens = adaptive.then_some(retry);
        let threads = u32::try_from(bounded(threads, 2)?).map_err(|_| candidate::invalid())?;
        let queue_capacity =
            usize::try_from(bounded(queue_capacity, 1)?).map_err(|_| candidate::invalid())?;
        let request_timeout_seconds = bounded(request_timeout_seconds, 30)?;
        let startup_timeout_seconds = bounded(startup_timeout_seconds, 60)?;
        if !(8..=8192).contains(&context_tokens)
            || !(1..=16).contains(&threads)
            || retry_context_tokens.is_some_and(|large| large <= context_tokens || large > 8192)
        {
            return Err(candidate::invalid());
        }
        let limits = Limits::new(
            queue_capacity,
            Duration::from_secs(request_timeout_seconds),
            Duration::from_secs(startup_timeout_seconds),
        )
        .map_err(|_| candidate::invalid())?;
        let small = Configuration {
            device: Device::Cpu,
            allow_cpu_fallback: false,
            context_tokens,
            threads,
        };
        let mut held = self
            .held
            .as_ref()
            .ok_or_else(candidate::rejected)?
            .lock()
            .map_err(|_| candidate::rejected())?
            .take()
            .ok_or_else(candidate::rejected)?;
        let native = held.candidate.take().ok_or_else(candidate::rejected)?;
        let uses = Arc::clone(held.uses.as_ref().ok_or_else(candidate::rejected)?);
        let source_uses = Arc::clone(&uses);
        let source = move || {
            if !candidate::is_original_process() {
                return Err(RegistryError::Unavailable);
            }
            let mut timed = source_uses.lock().map_err(|_| RegistryError::Unavailable)?;
            timed
                .advance(boot_centiseconds().ok_or(RegistryError::Unavailable)?)
                .ok_or(RegistryError::Unavailable)?;
            HostUsePair::new(&timed.pair.0.borrowed(), &timed.pair.1.borrowed())
        };
        let session = py
            .allow_threads(move || match retry_context_tokens {
                Some(large) => native.start_adaptive(
                    source,
                    Box::new(held),
                    small,
                    Configuration {
                        context_tokens: large,
                        ..small
                    },
                    limits,
                ),
                None => native.start(source, Box::new(held), small, limits),
            })
            .map_err(runtime_error)?;
        Ok(PythonQuantizedSession {
            session: Some(Mutex::new(Some(session))),
            uses: Some(uses),
            pid: std::process::id(),
        })
    }
}

#[pyclass(frozen, name = "QuantizedSession")]
pub(super) struct PythonQuantizedSession {
    session: Option<Mutex<Option<HostSession>>>,
    uses: Option<SharedUses>,
    pid: u32,
}

impl Drop for PythonQuantizedSession {
    fn drop(&mut self) {
        if self.pid != std::process::id() {
            if let Some(value) = self.session.take() {
                std::mem::forget(value);
            }
            if let Some(value) = self.uses.take() {
                std::mem::forget(value);
            }
        }
    }
}

#[pymethods]
impl PythonQuantizedSession {
    /// Replace both caller-authenticated observations atomically.
    fn update_uses(
        &self,
        original: &Bound<'_, PyAny>,
        derivative: &Bound<'_, PyAny>,
    ) -> PyResult<()> {
        candidate::ensure_process()?;
        let first = OwnedUse::parse(original).ok();
        let second = OwnedUse::parse(derivative).ok();
        let session = self
            .session
            .as_ref()
            .ok_or_else(candidate::rejected)?
            .lock()
            .map_err(|_| candidate::rejected())?;
        if session.is_none() {
            return Err(candidate::rejected());
        }
        self.uses
            .as_ref()
            .ok_or_else(candidate::rejected)?
            .lock()
            .map_err(|_| candidate::rejected())?
            .replace(first, second, boot_centiseconds())
            .ok_or_else(candidate::rejected)?;
        Ok(())
    }

    #[pyo3(signature = (subject, body, *, html=None, attempts=None))]
    fn submit(
        &self,
        subject: &Bound<'_, PyAny>,
        body: &Bound<'_, PyAny>,
        html: Option<&Bound<'_, PyAny>>,
        attempts: Option<&Bound<'_, PyAny>>,
    ) -> PyResult<PythonQuantizedRequest> {
        candidate::ensure_process()?;
        let subject = super::safe_text(subject)?;
        let body = super::safe_text(body)?;
        let html = match html {
            None => false,
            Some(value) => value
                .downcast_exact::<PyBool>()
                .map_err(|_| candidate::invalid())?
                .is_true(),
        };
        let attempts = match attempts {
            None => 1,
            Some(value) => {
                u8::try_from(candidate::number(value)?).map_err(|_| candidate::invalid())?
            }
        };
        let format = if html {
            BodyFormat::Html
        } else {
            BodyFormat::Plain
        };
        let input = email::from_fields(subject, body, format, EmailLimits::default())
            .map_err(|_| candidate::invalid())?;
        let exact = email::from_fields(subject, body, format, EmailLimits::default())
            .map_err(|_| candidate::invalid())?;
        let settings = Settings::new(attempts).map_err(|_| candidate::invalid())?;
        let mut request = super::with_open(
            self.session.as_ref().ok_or_else(candidate::rejected)?,
            |session| session.submit(input, settings, true),
        )
        .map_err(runtime_error)?;
        let receipt = request.take_receipt().ok_or_else(candidate::rejected)?;
        let cancellation = request
            .cancellation_handle()
            .ok_or_else(candidate::rejected)?;
        Ok(PythonQuantizedRequest {
            wait: Some(Mutex::new(Some((request, receipt, exact)))),
            cancel: Some(Box::new(move || cancellation.cancel())),
            pid: std::process::id(),
        })
    }

    fn close(&self) -> PyResult<()> {
        candidate::ensure_process()?;
        super::close_slot(self.session.as_ref().ok_or_else(candidate::rejected)?);
        Ok(())
    }
}

#[pyclass(frozen, name = "QuantizedRequest")]
pub(super) struct PythonQuantizedRequest {
    wait: Option<Mutex<Option<(HostRequest, HostReceipt, PreparedEmail)>>>,
    cancel: Option<Box<dyn Fn() + Send + Sync>>,
    pid: u32,
}

impl Drop for PythonQuantizedRequest {
    fn drop(&mut self) {
        if self.pid != std::process::id() {
            if let Some(value) = self.wait.take() {
                std::mem::forget(value);
            }
            if let Some(value) = self.cancel.take() {
                std::mem::forget(value);
            }
        }
    }
}

#[pymethods]
impl PythonQuantizedRequest {
    fn result(&self, py: Python<'_>) -> PyResult<PythonQuantizedResult> {
        candidate::ensure_process()?;
        let (request, receipt, input) = self
            .wait
            .as_ref()
            .ok_or_else(candidate::rejected)?
            .lock()
            .map_err(|_| candidate::rejected())?
            .take()
            .ok_or_else(|| ClassificationError::new_err("request result already consumed"))?;
        let output = py
            .allow_threads(move || {
                let result = request.wait()?;
                receipt
                    .bind(result, &input)
                    .map_err(HostRequestError::Runtime)
            })
            .map_err(host_error)?;
        Ok(PythonQuantizedResult {
            result: Some(Mutex::new(output)),
            pid: std::process::id(),
        })
    }

    fn cancel(&self) -> PyResult<()> {
        candidate::ensure_process()?;
        (self.cancel.as_ref().ok_or_else(candidate::rejected)?)();
        Ok(())
    }
}

#[pyclass(frozen, name = "QuantizedResult")]
pub(super) struct PythonQuantizedResult {
    result: Option<Mutex<HostReceiptBoundResult>>,
    pid: u32,
}

impl Drop for PythonQuantizedResult {
    fn drop(&mut self) {
        if self.pid != std::process::id()
            && let Some(value) = self.result.take()
        {
            std::mem::forget(value);
        }
    }
}

#[pymethods]
impl PythonQuantizedResult {
    fn classification(&self) -> PyResult<String> {
        candidate::ensure_process()?;
        let result = self
            .result
            .as_ref()
            .ok_or_else(candidate::rejected)?
            .lock()
            .map_err(|_| candidate::rejected())?;
        serde_json::to_string(result.classification().map_err(runtime_error)?)
            .map_err(|_| ClassificationError::new_err("classification failed"))
    }

    /// Recheck on the same worker; the host still owns its publication fence.
    fn recheck(&self, py: Python<'_>, session: &PythonQuantizedSession) -> PyResult<()> {
        candidate::ensure_process()?;
        let result = self
            .result
            .as_ref()
            .ok_or_else(candidate::rejected)?
            .lock()
            .map_err(|_| candidate::rejected())?;
        let recheck = super::with_open(
            session.session.as_ref().ok_or_else(candidate::rejected)?,
            |worker| result.begin_recheck(worker),
        )
        .map_err(runtime_error)?;
        drop(result);
        py.allow_threads(move || recheck.wait())
            .map_err(runtime_error)
    }
}

pub(super) fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<PythonQuantizedCandidate>()?;
    m.add_class::<PythonQuantizedSession>()?;
    m.add_class::<PythonQuantizedRequest>()?;
    m.add_class::<PythonQuantizedResult>()?;
    m.add_function(wrap_pyfunction!(prepare_quantized_candidate, m)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::{OwnedUse, TimedUses};

    fn hex<const N: usize>(value: &str) -> [u8; N] {
        assert_eq!(value.len(), N * 2);
        let mut bytes = [0; N];
        for (index, byte) in bytes.iter_mut().enumerate() {
            *byte = u8::from_str_radix(&value[index * 2..index * 2 + 2], 16).unwrap();
        }
        bytes
    }

    fn use_for(name: &str, now: u64) -> OwnedUse {
        let (revision, issued, expires, revoked, signature) = match name {
            "r4" => (
                4,
                120,
                180,
                false,
                "803b555f5f782b7b73ec88308c663cd1ebac79af0c1244aa5e32b39e7d07bcee317d5e846a057fe93e90f3fcaa7b9208d28c970cd8fdaad8c00d77dc06c00e0a",
            ),
            "r5" => (
                5,
                120,
                180,
                false,
                "30864e4f5f803f0b726fb8a3c48b41be38030041ca2f0d5483db7552e256c619515ddad91b2c02c985981825549727863eccfaf4abb5f6eeb8917c7f607cd40c",
            ),
            "r5_revoked" => (
                5,
                120,
                180,
                true,
                "21aa6b9bf39cf5b77bb5b8f39b1c94afbb68f2ace88217fc570963411f633ff7351ec99cee80b9299ebcbda42cae45c05693735162095f0084a8397611cc9202",
            ),
            "r6" => (
                6,
                70,
                130,
                false,
                "e04ad3835125b8914195ba91db3ba09bd43cf276d3cdabc8c755bdfcd39fcc232bfdbf17e4f85335272d083e70305c0bd96ad6d26106f22ecb705564d362bd0b",
            ),
            "r7" => (
                7,
                160,
                190,
                true,
                "f3c7a6c7c11df46c40608a0580159c7b25bb3fc9733e6ef0d5ccb1530d8e157bc41c4608b07ad7688d5727fa73429d0339ab5533added1a79e271bc8bc4ee207",
            ),
            _ => panic!("unknown synthetic vector"),
        };
        let revoked = if revoked {
            format!("[\"{}\"]", "a".repeat(64))
        } else {
            "[]".to_owned()
        };
        let status = format!("{{\"expires_at\":{expires},\"installation_sha256\":\"{}\",\"issued_at\":{issued},\"revision\":{revision},\"revoked_grants\":{revoked},\"schema\":\"fdec-private-use-status/v1\"}}", "d".repeat(64)).into_bytes();
        OwnedUse::synthetic_status(
            hex("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"),
            status,
            hex(signature),
            now,
            1,
        )
    }

    fn initial() -> TimedUses {
        TimedUses::new((use_for("r5", 150), use_for("r5", 150)), 1000).unwrap()
    }

    #[test]
    fn reversed_partial_updates_record_both_statuses_and_fail_closed() {
        let mut uses = initial();
        assert!(
            uses.replace(
                Some(use_for("r4", 151)),
                Some(use_for("r6", 151)),
                Some(1000)
            )
            .is_none()
        );
        assert!(uses.advance(1000).is_none());
        assert!(
            uses.replace(
                Some(use_for("r5", 151)),
                Some(use_for("r5", 151)),
                Some(1000)
            )
            .is_none()
        );
        assert!(uses.advance(1000).is_none());
        assert!(
            uses.replace(
                Some(use_for("r5", 151)),
                Some(use_for("r6", 151)),
                Some(1000)
            )
            .is_none()
        );
        assert!(
            uses.replace(
                Some(use_for("r6", 151)),
                Some(use_for("r6", 151)),
                Some(1000)
            )
            .is_some()
        );
        assert_eq!(uses.advance(1000), Some(152));
    }

    #[test]
    fn malformed_peer_and_clock_failure_do_not_discard_newer_status() {
        let mut uses = initial();
        assert!(
            uses.replace(None, Some(use_for("r6", 151)), Some(1000))
                .is_none()
        );
        assert!(
            uses.replace(
                Some(use_for("r5", 151)),
                Some(use_for("r5", 151)),
                Some(1000)
            )
            .is_none()
        );
        assert!(
            uses.replace(
                Some(use_for("r5", 151)),
                Some(use_for("r6", 151)),
                Some(1000)
            )
            .is_none()
        );
        assert!(
            uses.replace(
                Some(use_for("r6", 151)),
                Some(use_for("r6", 151)),
                Some(1000)
            )
            .is_some()
        );
        assert!(
            uses.replace(Some(use_for("r7", 152)), Some(use_for("r7", 152)), None)
                .is_none()
        );
        assert!(uses.advance(1000).is_none());
        assert!(
            uses.replace(
                Some(use_for("r6", 152)),
                Some(use_for("r6", 152)),
                Some(1000)
            )
            .is_none()
        );
        assert!(
            uses.replace(
                Some(use_for("r7", 152)),
                Some(use_for("r7", 152)),
                Some(1000)
            )
            .is_some()
        );
    }

    #[test]
    fn same_revision_conflict_blocks_until_a_newer_signed_status() {
        let mut uses = initial();
        assert!(
            uses.replace(
                Some(use_for("r5_revoked", 151)),
                Some(use_for("r5", 151)),
                Some(1000)
            )
            .is_none()
        );
        assert!(uses.advance(1000).is_none());
        assert!(
            uses.replace(
                Some(use_for("r5", 151)),
                Some(use_for("r5", 151)),
                Some(1000)
            )
            .is_none()
        );
        assert!(
            uses.replace(
                Some(use_for("r6", 151)),
                Some(use_for("r5", 151)),
                Some(1000)
            )
            .is_none()
        );
        assert!(
            uses.replace(
                Some(use_for("r6", 151)),
                Some(use_for("r6", 151)),
                Some(1000)
            )
            .is_some()
        );
    }
}
