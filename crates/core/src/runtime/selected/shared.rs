//! Internal quantized shared worker. No model or mailbox admission is implied.
use super::*;
use crate::models::RegistryError;
use crate::models::selected::manifest::shared::quantized::{
    OwnedUsePair, QuantizedExecutionIdentity, QuantizedNativeSession, QuantizedPrepared,
    QuantizedRunError, UsePair,
};

mod bound;
#[allow(unused_imports)]
pub(crate) use bound::{
    QuantizedBoundClassification, QuantizedReceiptBoundClassification, QuantizedRecheckRequest,
    QuantizedRequest, QuantizedRequestReceipt,
};

/// A host source must return genuinely fresh, trusted observations. It must not
/// block indefinitely; dropping the runtime cannot interrupt an arbitrary host
/// callback. This is intentionally crate-private and grants no model authority.
type ObservationSource = Box<dyn FnMut() -> Result<OwnedUsePair, RegistryError> + Send>;

// Only the shared worker can attach its checked identity to a response.
pub(super) struct QuantizedWorkerOutput {
    outcome: SelectedOutcome,
    identity: Arc<QuantizedExecutionIdentity>,
}

pub(super) struct QuantizedRecheckJob {
    expected: Arc<QuantizedExecutionIdentity>,
    control: Control,
    response: mpsc::SyncSender<Result<(), RuntimeError>>,
}

impl QuantizedRecheckJob {
    pub(super) fn reject(self) {
        let _ = self.response.send(Err(RuntimeError::Unavailable));
    }
}

fn send_shared(
    response: SelectedJobResponse,
    result: Result<SelectedOutcome, SharedRequestError>,
    identity: &Arc<QuantizedExecutionIdentity>,
) {
    match response {
        SelectedJobResponse::Ordinary(sender) => {
            let _ = sender.send(result);
        }
        SelectedJobResponse::Quantized(sender) => {
            let _ = sender.send(result.map(|outcome| QuantizedWorkerOutput {
                outcome,
                identity: Arc::clone(identity),
            }));
        }
    }
}

#[cfg(all(test, feature = "synthetic-fixtures"))]
static TEST_FORGE_IDENTITY_AT: std::sync::atomic::AtomicUsize =
    std::sync::atomic::AtomicUsize::new(0);

#[cfg(all(test, feature = "synthetic-fixtures"))]
fn test_should_forge_identity() -> bool {
    TEST_FORGE_IDENTITY_AT
        .fetch_update(Ordering::SeqCst, Ordering::SeqCst, |count| {
            count.checked_sub(1)
        })
        .is_ok_and(|count| count == 1)
}

fn recheck_prepared_identity(
    prepared: &mut QuantizedPrepared,
    observation: &OwnedUsePair,
    identity: &QuantizedExecutionIdentity,
) -> Result<(), RegistryError> {
    #[cfg(all(test, feature = "synthetic-fixtures"))]
    if test_should_forge_identity() {
        prepared.test_forge_retained_size();
    }
    let (original, derivative) = observation.inputs();
    prepared.recheck_identity(&original, &derivative, identity)
}

fn recheck_session_identity(
    session: &mut QuantizedNativeSession<'_>,
    observation: &OwnedUsePair,
    identity: &QuantizedExecutionIdentity,
) -> Result<(), RegistryError> {
    #[cfg(all(test, feature = "synthetic-fixtures"))]
    if test_should_forge_identity() {
        session.test_forge_retained_size();
    }
    let (original, derivative) = observation.inputs();
    session.recheck_identity(&original, &derivative, identity)
}

struct SharedOwner {
    prepared: Option<QuantizedPrepared>,
    guard: Option<Box<dyn Send>>,
    permits: Vec<Permit>,
    pid: u32,
}

impl Drop for SharedOwner {
    fn drop(&mut self) {
        if self.pid != std::process::id() {
            if let Some(inner) = self.guard.take() {
                std::mem::forget(inner);
            }
            let permits = std::mem::take(&mut self.permits);
            std::mem::forget(permits);
        }
    }
}

/// Require a stable status snapshot throughout one request, in addition to
/// the session's two cryptographic checks for each model operation.
struct Observations<'a> {
    source: &'a mut ObservationSource,
    anchor: Option<ModelDigest>,
    latest_time: u64,
    latest_floor: u64,
}

impl Observations<'_> {
    fn next(&mut self) -> Result<OwnedUsePair, RegistryError> {
        let pair = (self.source)()?;
        let (original, derivative) = pair.inputs();
        let a = original.context;
        let b = derivative.context;
        if a.status_digest != b.status_digest
            || a.now_utc_seconds != b.now_utc_seconds
            || a.minimum_status_revision != b.minimum_status_revision
            || self.anchor.is_some_and(|digest| digest != a.status_digest)
            || a.now_utc_seconds < self.latest_time
            || a.minimum_status_revision < self.latest_floor
        {
            return Err(RegistryError::IntegrityMismatch);
        }
        self.anchor = Some(a.status_digest);
        self.latest_time = a.now_utc_seconds;
        self.latest_floor = a.minimum_status_revision;
        Ok(pair)
    }
}

fn recheck_on_worker(
    session: &mut QuantizedNativeSession<'_>,
    source: &mut ObservationSource,
    worker_identity: &Arc<QuantizedExecutionIdentity>,
    expected: &Arc<QuantizedExecutionIdentity>,
    control: &Control,
    shutdown: &AtomicBool,
) -> Result<(), RuntimeError> {
    let active = || {
        if control.should_stop() {
            Err(stopped(control))
        } else if shutdown.load(Ordering::Acquire) {
            Err(RuntimeError::Unavailable)
        } else {
            Ok(())
        }
    };
    active()?;
    // This checks worker ownership only, before touching its candidate. It is
    // not a positive comparison of model identity or current authority.
    if !Arc::ptr_eq(worker_identity, expected) {
        return Err(RuntimeError::Unavailable);
    }
    let mut observations = Observations {
        source,
        anchor: None,
        latest_time: 0,
        latest_floor: 0,
    };
    for _ in 0..2 {
        active()?;
        let pair = observations.next().map_err(|_| failure(control))?;
        active()?;
        recheck_session_identity(session, &pair, expected).map_err(|_| failure(control))?;
    }
    active()
}

fn failure(control: &Control) -> RuntimeError {
    if control.should_stop() {
        stopped(control)
    } else {
        RuntimeError::ClassificationFailed
    }
}

#[allow(dead_code)] // Used by the crate-private shared worker when selected by a host.
fn route_failure(error: QuantizedRunError, control: &Control) -> SharedRequestError {
    if control.should_stop() {
        return SharedRequestError::Runtime(stopped(control));
    }
    match error {
        QuantizedRunError::NativeContextLimit => SharedRequestError::NativeContextLimit,
        _ => SharedRequestError::Runtime(RuntimeError::ClassificationFailed),
    }
}

trait SharedRoute {
    fn general(
        &mut self,
        first: bool,
        email: &PreparedEmail,
        settings: Settings,
        before: &OwnedUsePair,
        after: &mut dyn FnMut() -> Result<OwnedUsePair, RegistryError>,
        control: &Control,
        strict: bool,
    ) -> Result<Outcome, SharedRequestError>;
    fn security(
        &mut self,
        email: &PreparedEmail,
        before: &OwnedUsePair,
        after: &mut dyn FnMut() -> Result<OwnedUsePair, RegistryError>,
        control: &Control,
        strict: bool,
    ) -> Result<(Decision, Decision), SharedRequestError>;
    fn recheck(&mut self, observation: &OwnedUsePair) -> Result<(), RuntimeError>;
}

struct BoundRoute<'a, 'b> {
    session: &'a mut QuantizedNativeSession<'b>,
    identity: &'a QuantizedExecutionIdentity,
}

impl SharedRoute for BoundRoute<'_, '_> {
    fn general(
        &mut self,
        first: bool,
        email: &PreparedEmail,
        settings: Settings,
        before: &OwnedUsePair,
        after: &mut dyn FnMut() -> Result<OwnedUsePair, RegistryError>,
        control: &Control,
        strict: bool,
    ) -> Result<Outcome, SharedRequestError> {
        let (original, derivative) = before.inputs();
        let result = if strict {
            self.session.classify_role_strict(
                usize::from(!first),
                email,
                settings,
                &original,
                &derivative,
                after,
                control,
            )
        } else if first {
            self.session
                .classify_833(email, settings, &original, &derivative, after, control)
        } else {
            self.session
                .classify_1234(email, settings, &original, &derivative, after, control)
        };
        result.map_err(|error| route_failure(error, control))
    }
    fn security(
        &mut self,
        email: &PreparedEmail,
        before: &OwnedUsePair,
        after: &mut dyn FnMut() -> Result<OwnedUsePair, RegistryError>,
        control: &Control,
        strict: bool,
    ) -> Result<(Decision, Decision), SharedRequestError> {
        let (original, derivative) = before.inputs();
        let result = if strict {
            self.session
                .security_decisions_strict(email, &original, &derivative, after, control)
        } else {
            self.session
                .security_decisions(email, &original, &derivative, after, control)
        };
        result.map_err(|error| route_failure(error, control))
    }
    fn recheck(&mut self, observation: &OwnedUsePair) -> Result<(), RuntimeError> {
        recheck_session_identity(self.session, observation, self.identity)
            .map_err(|_| RuntimeError::Unavailable)
    }
}

#[cfg(test)]
fn classify<R: SharedRoute>(
    session: &mut R,
    source: &mut ObservationSource,
    profile: SelectedModelProfile,
    email: &PreparedEmail,
    settings: Settings,
    control: &Control,
    strict: bool,
) -> Result<SelectedOutcome, SharedRequestError> {
    let mut observations = Observations {
        source,
        anchor: None,
        latest_time: 0,
        latest_floor: 0,
    };
    classify_observed(
        session,
        &mut observations,
        profile,
        email,
        settings,
        control,
        strict,
    )
}

fn classify_observed<R: SharedRoute>(
    session: &mut R,
    observations: &mut Observations<'_>,
    profile: SelectedModelProfile,
    email: &PreparedEmail,
    settings: Settings,
    control: &Control,
    strict: bool,
) -> Result<SelectedOutcome, SharedRequestError> {
    let mut general = |first: bool| {
        let before = observations.next().map_err(|_| failure(control))?;
        session.general(
            first,
            email,
            settings,
            &before,
            &mut || observations.next(),
            control,
            strict,
        )
    };
    let topics = profile.provider_833().then(|| general(true)).transpose()?;
    let primary = profile
        .provider_1234()
        .then(|| general(false))
        .transpose()?;
    let general = if topics.is_none() && primary.is_none() {
        classifier::SelectedGeneralFields::unavailable()
    } else {
        classifier::compose_selected_general(topics.as_ref(), primary.as_ref())
            .or_else(|| classifier::compose_selected_general(topics.as_ref(), topics.as_ref()))
            .or_else(|| classifier::compose_selected_general(primary.as_ref(), primary.as_ref()))
            .ok_or(RuntimeError::ClassificationFailed)?
    };
    let (spam, phishing) = if profile.base_encoder() {
        let before = observations.next().map_err(|_| failure(control))?;
        session.security(email, &before, &mut || observations.next(), control, strict)?
    } else {
        let missing = Decision::Abstained(crate::schema::calibration::Abstention::Unsupported);
        (missing, missing)
    };
    if control.should_stop() {
        return Err(stopped(control).into());
    }
    let final_observation = observations.next().map_err(|_| failure(control))?;
    session
        .recheck(&final_observation)
        .map_err(|_| failure(control))?;
    if control.should_stop() {
        return Err(stopped(control).into());
    }
    Ok(SelectedOutcome {
        general,
        spam,
        phishing,
    })
}

#[cfg(all(test, feature = "synthetic-fixtures"))]
static TEST_FAIL_NEXT_REOPEN: AtomicBool = AtomicBool::new(false);

// Reopening destroys the previous session before this function is called.
// A failed open terminates the worker; no caller may reuse a partially opened
// session or treat the context signal as authority.
fn open_observed<'a>(
    prepared: &'a mut QuantizedPrepared,
    observations: &mut Observations<'_>,
    identity: &QuantizedExecutionIdentity,
    config: Configuration,
    control: &Control,
) -> Result<QuantizedNativeSession<'a>, SharedRequestError> {
    if control.should_stop() {
        return Err(stopped(control).into());
    }
    let before = observations.next().map_err(|_| failure(control))?;
    if control.should_stop() {
        return Err(stopped(control).into());
    }
    recheck_prepared_identity(prepared, &before, identity).map_err(|_| failure(control))?;
    if control.should_stop() {
        return Err(stopped(control).into());
    }
    #[cfg(all(test, feature = "synthetic-fixtures"))]
    if TEST_FAIL_NEXT_REOPEN.swap(false, Ordering::SeqCst) {
        return Err(failure(control).into());
    }
    let (original, derivative) = before.inputs();
    let mut session = prepared
        .open_native(&original, &derivative, config, control)
        .map_err(|_| failure(control))?;
    if control.should_stop() {
        return Err(stopped(control).into());
    }
    let after = observations.next().map_err(|_| failure(control))?;
    recheck_session_identity(&mut session, &after, identity).map_err(|_| failure(control))?;
    if control.should_stop() {
        return Err(stopped(control).into());
    }
    Ok(session)
}

impl SelectedRuntime {
    #[cfg(test)]
    pub(crate) fn test_active_mutex(&self) -> Arc<Mutex<Option<Control>>> {
        Arc::clone(self.active.as_ref().unwrap())
    }

    #[cfg(test)]
    pub(crate) fn test_mark_shared_origin(&mut self) {
        self.shared_origin_pid = Some(std::process::id());
    }

    #[cfg(all(test, feature = "synthetic-fixtures"))]
    pub(crate) fn test_forge_identity_at(check: usize) {
        TEST_FORGE_IDENTITY_AT.store(check, Ordering::SeqCst);
    }

    #[cfg(all(test, feature = "synthetic-fixtures"))]
    pub(crate) fn test_identity_pending() -> usize {
        TEST_FORGE_IDENTITY_AT.load(Ordering::SeqCst)
    }

    #[cfg(all(test, feature = "synthetic-fixtures"))]
    pub(crate) fn test_fail_next_reopen() {
        TEST_FAIL_NEXT_REOPEN.store(true, Ordering::SeqCst);
    }

    #[cfg(test)]
    pub(crate) fn test_shared_budget_usage() -> usize {
        GLOBAL_BUDGET
            .get()
            .map_or(0, |budget| budget.0.lock().unwrap().sessions)
    }

    /// Internal-only worker for a previously prepared exact derivative. The
    /// host supplies an independently trusted, fresh source and retains its
    /// own authorization/publication checks. Legacy result binding is disabled
    /// because it identifies only the original model, not this derivative.
    #[allow(dead_code)]
    pub(crate) fn start_shared(
        prepared: QuantizedPrepared,
        source: ObservationSource,
        guard: Box<dyn Send>,
        config: Configuration,
        limits: Limits,
    ) -> Result<Self, RuntimeError> {
        Self::start_shared_inner(prepared, source, guard, config, None, limits)
    }

    /// Opt in to one full retry with a larger CPU context for requests made
    /// with `submit_context_checked`; ordinary `submit` retains legacy behavior.
    /// A result is delivered only after restoring the smaller session, which
    /// also consumes the original request deadline. The supplied host guard
    /// must account for the maximum context; runtime budget does not itself
    /// bound memory. Native reload can exceed a request deadline before it
    /// cooperatively returns, so ownership remains held through teardown.
    #[allow(dead_code)]
    pub(crate) fn start_shared_adaptive(
        prepared: QuantizedPrepared,
        source: ObservationSource,
        guard: Box<dyn Send>,
        small: Configuration,
        large: Configuration,
        limits: Limits,
    ) -> Result<Self, RuntimeError> {
        Self::start_shared_inner(prepared, source, guard, small, Some(large), limits)
    }

    fn start_shared_inner(
        prepared: QuantizedPrepared,
        source: ObservationSource,
        guard: Box<dyn Send>,
        config: Configuration,
        large: Option<Configuration>,
        limits: Limits,
    ) -> Result<Self, RuntimeError> {
        let pid = prepared.origin_pid();
        let mut owner = SharedOwner {
            prepared: Some(prepared),
            guard: Some(guard),
            permits: Vec::new(),
            pid,
        };
        if pid != std::process::id() || config.device != Device::Cpu {
            return Err(RuntimeError::Unavailable);
        }
        if large.is_some_and(|other| {
            other.device != Device::Cpu
                || other.threads != config.threads
                || other.allow_cpu_fallback != config.allow_cpu_fallback
                || other.context_tokens <= config.context_tokens
                || other.context_tokens > 8192
        }) {
            return Err(RuntimeError::InvalidLimits);
        }
        let profile = owner
            .prepared
            .as_ref()
            .ok_or(RuntimeError::Unavailable)?
            .checked()
            .and_then(|checked| checked.profile())
            .map_err(|_| RuntimeError::Unavailable)?;
        // The evaluated classifier reserves 512 output tokens in addition to
        // the prompt. This minimum is tested with a synthetic canonical
        // template; the selected model and longer inputs require separate checks.
        if (profile.provider_833() || profile.provider_1234()) && config.context_tokens < 1024 {
            return Err(RuntimeError::InvalidLimits);
        }
        let budget = GLOBAL_BUDGET
            .get_or_init(|| Arc::new(Budget::default()))
            .clone();
        for _ in 0..profile.count() {
            owner.permits.push(budget.acquire(config)?);
        }
        let (sender, receiver) = mpsc::sync_channel::<SelectedCommand>(limits.queue_capacity);
        let (ready_sender, ready_receiver) = mpsc::sync_channel(1);
        let shutdown = Arc::new(AtomicBool::new(false));
        let active = Arc::new(Mutex::new(None::<Control>));
        let worker_shutdown = Arc::clone(&shutdown);
        let worker_active = Arc::clone(&active);
        let startup_deadline = Instant::now()
            .checked_add(limits.startup_timeout)
            .ok_or(RuntimeError::InvalidLimits)?;
        let startup = Control::new(startup_deadline);
        let worker_startup = startup.clone();
        thread::Builder::new()
            .name("fdec-shared-selected".into())
            .spawn(move || {
                let mut owner = owner;
                let Some(mut prepared) = owner.prepared.take() else {
                    return;
                };
                let mut source = source;
                let mut startup_observations = Observations {
                    source: &mut source,
                    anchor: None,
                    latest_time: 0,
                    latest_floor: 0,
                };
                let begin = match startup_observations.next() {
                    Ok(value) => value,
                    Err(_) => {
                        let _ = ready_sender.send(Err(RuntimeError::Unavailable));
                        return;
                    }
                };
                let (original, derivative) = begin.inputs();
                if worker_startup.should_stop() || worker_shutdown.load(Ordering::Acquire) {
                    let _ = ready_sender.send(Err(RuntimeError::Unavailable));
                    return;
                }
                let identity = match prepared.execution_identity(&original, &derivative) {
                    Ok(value) => Arc::new(value),
                    Err(_) => {
                        let _ = ready_sender.send(Err(RuntimeError::Unavailable));
                        return;
                    }
                };
                if worker_startup.should_stop() || worker_shutdown.load(Ordering::Acquire) {
                    let _ = ready_sender.send(Err(RuntimeError::Unavailable));
                    return;
                }
                let mut session =
                    match prepared.open_native(&original, &derivative, config, &worker_startup) {
                        Ok(session) => session,
                        Err(_) => {
                            let _ = ready_sender.send(Err(RuntimeError::Unavailable));
                            return;
                        }
                    };
                let after = match startup_observations.next() {
                    Ok(value) => value,
                    Err(_) => {
                        let _ = ready_sender.send(Err(RuntimeError::Unavailable));
                        return;
                    }
                };
                if recheck_session_identity(&mut session, &after, &identity).is_err()
                    || worker_startup.should_stop()
                    || worker_shutdown.load(Ordering::Acquire)
                    || ready_sender.send(Ok(())).is_err()
                {
                    return;
                }
                drop(startup_observations);
                while let Ok(command) = receiver.recv() {
                    if worker_shutdown.load(Ordering::Acquire) {
                        break;
                    }
                    let job = match command {
                        SelectedCommand::Classify(job) => job,
                        SelectedCommand::Recheck(job) => {
                            if let Ok(mut active) = worker_active.lock() {
                                *active = Some(job.control.clone());
                            } else {
                                break;
                            }
                            let result = recheck_on_worker(
                                &mut session,
                                &mut source,
                                &identity,
                                &job.expected,
                                &job.control,
                                &worker_shutdown,
                            );
                            if let Ok(mut active) = worker_active.lock() {
                                *active = None;
                            }
                            let _ = job.response.send(result);
                            continue;
                        }
                    };
                    if let Ok(mut active) = worker_active.lock() {
                        *active = Some(job.control.clone());
                    } else {
                        break;
                    }
                    let mut observations = Observations {
                        source: &mut source,
                        anchor: None,
                        latest_time: 0,
                        latest_floor: 0,
                    };
                    let first =
                        if worker_shutdown.load(Ordering::Acquire) || job.control.should_stop() {
                            Err(stopped(&job.control).into())
                        } else {
                            classify_observed(
                                &mut BoundRoute {
                                    session: &mut session,
                                    identity: &identity,
                                },
                                &mut observations,
                                profile,
                                &job.email,
                                job.settings,
                                &job.control,
                                job.strict_context,
                            )
                        };
                    let result = if job.strict_context
                        && large.is_some()
                        && matches!(first, Err(SharedRequestError::NativeContextLimit))
                        && !job.control.should_stop()
                        && !worker_shutdown.load(Ordering::Acquire)
                    {
                        // Release the small model/context before loading the larger
                        // one, while keeping the same request and status anchor.
                        drop(session);
                        let mut bigger = match open_observed(
                            &mut prepared,
                            &mut observations,
                            &identity,
                            large.expect("checked"),
                            &job.control,
                        ) {
                            Ok(value) => value,
                            Err(error) => {
                                if let Ok(mut active) = worker_active.lock() {
                                    *active = None;
                                }
                                job.response.send_unbound(Err(error));
                                break;
                            }
                        };
                        let retry = classify_observed(
                            &mut BoundRoute {
                                session: &mut bigger,
                                identity: &identity,
                            },
                            &mut observations,
                            profile,
                            &job.email,
                            job.settings,
                            &job.control,
                            true,
                        );
                        drop(bigger);
                        session = match open_observed(
                            &mut prepared,
                            &mut observations,
                            &identity,
                            config,
                            &job.control,
                        ) {
                            Ok(value) => value,
                            Err(error) => {
                                if let Ok(mut active) = worker_active.lock() {
                                    *active = None;
                                }
                                job.response.send_unbound(Err(error));
                                break;
                            }
                        };
                        retry
                    } else {
                        first
                    };
                    if let Ok(mut active) = worker_active.lock() {
                        *active = None;
                    }
                    send_shared(job.response, result, &identity);
                }
            })
            .map_err(|_| RuntimeError::Unavailable)?;
        match ready_receiver.recv_timeout(limits.startup_timeout) {
            Ok(result) => result?,
            Err(mpsc::RecvTimeoutError::Timeout) => {
                startup.cancel();
                shutdown.store(true, Ordering::Release);
                return Err(RuntimeError::Timeout);
            }
            Err(mpsc::RecvTimeoutError::Disconnected) => {
                startup.cancel();
                return Err(RuntimeError::Unavailable);
            }
        }
        Ok(Self {
            sender: Some(sender),
            shutdown: Some(shutdown),
            active: Some(active),
            request_timeout: limits.request_timeout,
            execution_binding: None,
            supports_context_diagnostic: true,
            shared_origin_pid: Some(pid),
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::classifier::Origin;
    use crate::email::{BodyFormat, Limits as EmailLimits, from_fields};
    use crate::models::selected::use_authority::{OwnedSignedUse, UseContext};

    fn pair(status: char, now: u64) -> OwnedUsePair {
        let context = UseContext {
            manifest_digest: ModelDigest::parse(&"a".repeat(64)).unwrap(),
            description_digest: ModelDigest::parse(&"b".repeat(64)).unwrap(),
            installation_digest: ModelDigest::parse(&"c".repeat(64)).unwrap(),
            status_digest: ModelDigest::parse(&status.to_string().repeat(64)).unwrap(),
            minimum_status_revision: 5,
            now_utc_seconds: now,
            maximum_status_age_seconds: 60,
            maximum_grant_lifetime_seconds: 100,
        };
        let make =
            || OwnedSignedUse::new([1; 32], vec![1], [2; 64], vec![3], [4; 64], context).unwrap();
        OwnedUsePair::new(make(), make())
    }

    #[derive(Default)]
    struct FakeRoute {
        calls: Vec<u8>,
        context_at: Option<u8>,
    }
    impl SharedRoute for FakeRoute {
        fn general(
            &mut self,
            first: bool,
            _: &PreparedEmail,
            _: Settings,
            _: &OwnedUsePair,
            after: &mut dyn FnMut() -> Result<OwnedUsePair, RegistryError>,
            _: &Control,
            strict: bool,
        ) -> Result<Outcome, SharedRequestError> {
            let role = if first { 1 } else { 2 };
            self.calls.push(role);
            if strict && self.context_at == Some(role) {
                return Err(SharedRequestError::NativeContextLimit);
            }
            after().map_err(|_| RuntimeError::Unavailable)?;
            let mut classification: Classification = serde_json::from_str(include_str!(
                "../../../../../schemas/examples/classified.json"
            ))
            .unwrap();
            classification.priority = if first {
                crate::schema::Priority::Low
            } else {
                crate::schema::Priority::Urgent
            };
            Ok(Outcome {
                classification,
                origin: Origin::UncalibratedModel,
                attempts: 1,
            })
        }
        fn security(
            &mut self,
            _: &PreparedEmail,
            _: &OwnedUsePair,
            after: &mut dyn FnMut() -> Result<OwnedUsePair, RegistryError>,
            _: &Control,
            strict: bool,
        ) -> Result<(Decision, Decision), SharedRequestError> {
            self.calls.push(3);
            if strict && self.context_at == Some(3) {
                return Err(SharedRequestError::NativeContextLimit);
            }
            after().map_err(|_| RuntimeError::Unavailable)?;
            Ok((Decision::Flagged, Decision::Clear))
        }
        fn recheck(&mut self, _: &OwnedUsePair) -> Result<(), RuntimeError> {
            self.calls.push(4);
            Ok(())
        }
    }

    fn email() -> PreparedEmail {
        from_fields(
            "fixture",
            "alpha",
            BodyFormat::Plain,
            EmailLimits::default(),
        )
        .unwrap()
    }
    fn control() -> Control {
        Control::new(Instant::now() + Duration::from_secs(5))
    }

    #[test]
    fn shared_route_composes_every_profile_and_fences_full_request() {
        for mask in 1..8 {
            let profile =
                SelectedModelProfile::new(mask & 1 != 0, mask & 2 != 0, mask & 4 != 0).unwrap();
            let mut source: ObservationSource = Box::new(|| Ok(pair('d', 150)));
            let mut route = FakeRoute::default();
            let result = classify(
                &mut route,
                &mut source,
                profile,
                &email(),
                Settings::new(1).unwrap(),
                &control(),
                false,
            )
            .unwrap();
            let expected: Vec<_> = [(1, 1), (2, 2), (4, 3)]
                .into_iter()
                .filter_map(|(bit, role)| (mask & bit != 0).then_some(role))
                .chain([4])
                .collect();
            assert_eq!(route.calls, expected);
            assert_eq!(result.general_available(), mask & 3 != 0);
            if mask & 3 != 0 {
                assert_eq!(
                    result.general.priority(),
                    if mask & 2 != 0 {
                        crate::schema::Priority::Urgent
                    } else {
                        crate::schema::Priority::Low
                    }
                );
            }
            assert_eq!(
                result.spam,
                if mask & 4 != 0 {
                    Decision::Flagged
                } else {
                    Decision::Abstained(crate::schema::calibration::Abstention::Unsupported)
                }
            );
        }
    }

    #[test]
    fn shared_route_rejects_missing_or_changed_observation_at_each_boundary() {
        for fail_at in 0..7 {
            for changed in [false, true] {
                let mut index = 0;
                let mut source: ObservationSource = Box::new(move || {
                    let step = index;
                    index += 1;
                    if step == fail_at && !changed {
                        return Err(RegistryError::Unavailable);
                    }
                    Ok(pair(
                        if step == fail_at && changed { 'e' } else { 'd' },
                        150,
                    ))
                });
                let result = classify(
                    &mut FakeRoute::default(),
                    &mut source,
                    SelectedModelProfile::FULL,
                    &email(),
                    Settings::new(1).unwrap(),
                    &control(),
                    false,
                );
                // The first observation establishes the anchor; a changed first
                // observation is rejected by the following unchanged one.
                assert!(result.is_err());
            }
        }
    }

    #[test]
    fn shared_route_strict_context_stops_without_partial_result_for_all_profiles() {
        for mask in 1..8 {
            let profile =
                SelectedModelProfile::new(mask & 1 != 0, mask & 2 != 0, mask & 4 != 0).unwrap();
            for role in 1..=3 {
                let mut source: ObservationSource = Box::new(|| Ok(pair('d', 150)));
                let mut route = FakeRoute {
                    calls: Vec::new(),
                    context_at: Some(role),
                };
                let result = classify(
                    &mut route,
                    &mut source,
                    profile,
                    &email(),
                    Settings::new(1).unwrap(),
                    &control(),
                    true,
                );
                if mask & (1 << (role - 1)) != 0 {
                    assert!(matches!(
                        result,
                        Err(SharedRequestError::NativeContextLimit)
                    ));
                    assert_eq!(route.calls.last(), Some(&role));
                    assert!(!route.calls.contains(&4));
                } else {
                    assert!(result.is_ok());
                    assert_eq!(route.calls.last(), Some(&4));
                }
                let mut source: ObservationSource = Box::new(|| Ok(pair('d', 150)));
                let mut legacy = FakeRoute {
                    calls: Vec::new(),
                    context_at: Some(role),
                };
                assert!(
                    classify(
                        &mut legacy,
                        &mut source,
                        profile,
                        &email(),
                        Settings::new(1).unwrap(),
                        &control(),
                        false
                    )
                    .is_ok()
                );
            }
        }
    }

    #[test]
    fn shared_context_is_request_scoped_and_stop_wins_at_delivery() {
        fn request(error: SharedRequestError) -> SelectedRequest {
            let (sender, receiver) = mpsc::sync_channel(1);
            assert!(sender.send(Err(error)).is_ok());
            let deadline = Instant::now() + Duration::from_secs(5);
            SelectedRequest {
                receiver,
                control: Control::new(deadline),
                deadline,
                execution_binding: None,
                receipt_marker: None,
                receipt_taken: false,
                input_digest: None,
            }
        }
        let strict = request(SharedRequestError::NativeContextLimit);
        let legacy = request(SharedRequestError::NativeContextLimit);
        assert!(matches!(
            strict.wait_context_checked(),
            Err(SharedRequestError::NativeContextLimit)
        ));
        assert!(matches!(
            legacy.wait(),
            Err(RuntimeError::ClassificationFailed)
        ));
        let cancelled = request(SharedRequestError::NativeContextLimit);
        cancelled.cancel();
        assert!(matches!(
            cancelled.wait_context_checked(),
            Err(SharedRequestError::Runtime(RuntimeError::Cancelled))
        ));
        let control = control();
        assert!(matches!(
            route_failure(
                QuantizedRunError::Verification(RegistryError::Unavailable),
                &control
            ),
            SharedRequestError::Runtime(RuntimeError::ClassificationFailed)
        ));
        assert!(matches!(
            route_failure(
                QuantizedRunError::Classifier(classifier::ClassifyError::InputTooLong),
                &control
            ),
            SharedRequestError::Runtime(RuntimeError::ClassificationFailed)
        ));
        control.cancel();
        assert!(matches!(
            route_failure(QuantizedRunError::NativeContextLimit, &control),
            SharedRequestError::Runtime(RuntimeError::Cancelled)
        ));
    }

    #[test]
    fn owned_observation_rejects_excess_capacity() {
        let context = *pair('d', 150).inputs().0.context;
        let mut oversized = Vec::with_capacity(200_000);
        oversized.push(1);
        assert!(
            OwnedSignedUse::new([1; 32], vec![1], [2; 64], oversized, [3; 64], context).is_err()
        );
        let mut oversized_grant = Vec::with_capacity(10_000);
        oversized_grant.push(1);
        assert!(
            OwnedSignedUse::new([1; 32], oversized_grant, [2; 64], vec![1], [3; 64], context)
                .is_err()
        );
    }
}
