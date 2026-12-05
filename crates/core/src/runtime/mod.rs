//! Bounded, single-owner inference sessions. No mailbox actions are performed.
use crate::classifier::{self, Outcome, Settings};
use crate::email::PreparedEmail;
use crate::inference::{
    self, AdmittedModel, Configuration, Control, Device, InferenceError, Model,
};
use std::fmt;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex, OnceLock, mpsc};
use std::thread;
use std::time::{Duration, Instant};

pub mod selected;

const MAX_QUEUE: usize = 32;
const MAX_MESSAGE_BYTES: usize = 16 * 1024;
const MAX_SESSIONS: usize = 4;
const MAX_THREADS: u32 = 32;
const MAX_GPU_SESSIONS: usize = 1;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RuntimeError {
    InvalidLimits,
    InputRejected,
    Busy,
    ResourceLimit,
    Unavailable,
    Cancelled,
    Timeout,
    ClassificationFailed,
}
impl fmt::Display for RuntimeError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(match self {
            Self::InvalidLimits => "invalid runtime limits",
            Self::InputRejected => "input rejected",
            Self::Busy => "inference queue full",
            Self::ResourceLimit => "inference resource limit reached",
            Self::Unavailable => "inference session unavailable",
            Self::Cancelled => "request cancelled",
            Self::Timeout => "request deadline exceeded",
            Self::ClassificationFailed => "classification failed",
        })
    }
}
impl std::error::Error for RuntimeError {}

#[derive(Clone, Copy)]
pub struct Limits {
    queue_capacity: usize,
    request_timeout: Duration,
    startup_timeout: Duration,
}
impl Limits {
    pub fn new(
        queue_capacity: usize,
        request_timeout: Duration,
        startup_timeout: Duration,
    ) -> Result<Self, RuntimeError> {
        if !(1..=MAX_QUEUE).contains(&queue_capacity)
            || request_timeout.is_zero()
            || request_timeout > Duration::from_secs(300)
            || startup_timeout.is_zero()
            || startup_timeout > Duration::from_secs(300)
        {
            return Err(RuntimeError::InvalidLimits);
        }
        Ok(Self {
            queue_capacity,
            request_timeout,
            startup_timeout,
        })
    }
}

#[derive(Default)]
struct Used {
    sessions: usize,
    threads: u32,
    gpu: usize,
}
#[derive(Default)]
struct Budget(Mutex<Used>);
static GLOBAL_BUDGET: OnceLock<Arc<Budget>> = OnceLock::new();
struct Permit {
    budget: Arc<Budget>,
    threads: u32,
    gpu: bool,
}
impl Budget {
    fn acquire(self: &Arc<Self>, config: Configuration) -> Result<Permit, RuntimeError> {
        if !(1..=16).contains(&config.threads) || !(8..=8192).contains(&config.context_tokens) {
            return Err(RuntimeError::InvalidLimits);
        }
        let gpu = config.device == Device::Gpu;
        let mut used = self.0.lock().map_err(|_| RuntimeError::Unavailable)?;
        if used.sessions >= MAX_SESSIONS
            || used.threads + config.threads > MAX_THREADS
            || (gpu && used.gpu >= MAX_GPU_SESSIONS)
        {
            return Err(RuntimeError::ResourceLimit);
        }
        used.sessions += 1;
        used.threads += config.threads;
        used.gpu += usize::from(gpu);
        Ok(Permit {
            budget: Arc::clone(self),
            threads: config.threads,
            gpu,
        })
    }
}
impl Drop for Permit {
    fn drop(&mut self) {
        // A poisoned budget fails closed; recover only to release the existing reservation.
        let mut used = self.budget.0.lock().unwrap_or_else(|e| e.into_inner());
        used.sessions -= 1;
        used.threads -= self.threads;
        used.gpu -= usize::from(self.gpu);
    }
}

struct Job {
    email: PreparedEmail,
    settings: Settings,
    control: Control,
    response: mpsc::SyncSender<Result<Outcome, RuntimeError>>,
}

/// Owns exactly one model on a dedicated thread. The queue is nonblocking and bounded.
pub struct Runtime {
    sender: mpsc::SyncSender<Job>,
    shutdown: Arc<AtomicBool>,
    active: Arc<Mutex<Option<Control>>>,
    request_timeout: Duration,
    device: Device,
}

impl Runtime {
    pub fn start(
        model: AdmittedModel,
        config: Configuration,
        limits: Limits,
    ) -> Result<Self, RuntimeError> {
        let evaluated_prompt = model.evaluated_prompt.clone();
        let budget = GLOBAL_BUDGET
            .get_or_init(|| Arc::new(Budget::default()))
            .clone();
        Self::start_inner_with_prompt(
            move || inference::load(&model, config),
            config,
            limits,
            budget,
            evaluated_prompt,
        )
    }

    #[cfg(test)]
    fn start_inner<F>(
        factory: F,
        config: Configuration,
        limits: Limits,
        budget: Arc<Budget>,
    ) -> Result<Self, RuntimeError>
    where
        F: FnOnce() -> Result<Box<dyn Model>, InferenceError> + Send + 'static,
    {
        Self::start_inner_with_prompt(factory, config, limits, budget, None)
    }

    fn start_inner_with_prompt<F>(
        factory: F,
        config: Configuration,
        limits: Limits,
        budget: Arc<Budget>,
        evaluated_prompt: Option<Arc<classifier::EvaluatedPrompt>>,
    ) -> Result<Self, RuntimeError>
    where
        F: FnOnce() -> Result<Box<dyn Model>, InferenceError> + Send + 'static,
    {
        let permit = budget.acquire(config)?;
        let (sender, receiver) = mpsc::sync_channel::<Job>(limits.queue_capacity);
        let (ready_sender, ready_receiver) = mpsc::sync_channel(1);
        let shutdown = Arc::new(AtomicBool::new(false));
        let active = Arc::new(Mutex::new(None::<Control>));
        let worker_shutdown = Arc::clone(&shutdown);
        let worker_active = Arc::clone(&active);
        thread::Builder::new()
            .name("fdec-inference".into())
            .spawn(move || {
                let _permit = permit;
                let mut model = match factory() {
                    Ok(model) => model,
                    Err(_) => {
                        let _ = ready_sender.send(Err(RuntimeError::Unavailable));
                        return;
                    }
                };
                if worker_shutdown.load(Ordering::Acquire)
                    || ready_sender.send(Ok(model.effective_device())).is_err()
                {
                    return;
                }
                while let Ok(job) = receiver.recv() {
                    if worker_shutdown.load(Ordering::Acquire) {
                        break;
                    }
                    if let Ok(mut active) = worker_active.lock() {
                        *active = Some(job.control.clone());
                    } else {
                        break;
                    }
                    let result =
                        if worker_shutdown.load(Ordering::Acquire) || job.control.should_stop() {
                            Err(stopped(&job.control))
                        } else {
                            let result = match evaluated_prompt.as_deref() {
                                Some(prompt) => classifier::classify_evaluated_controlled(
                                    &mut *model,
                                    &job.email,
                                    job.settings,
                                    prompt,
                                    &job.control,
                                ),
                                None => classifier::classify_controlled(
                                    &mut *model,
                                    &job.email,
                                    job.settings,
                                    &job.control,
                                ),
                            };
                            if job.control.should_stop() {
                                Err(stopped(&job.control))
                            } else {
                                result.map_err(|_| RuntimeError::ClassificationFailed)
                            }
                        };
                    if let Ok(mut active) = worker_active.lock() {
                        *active = None;
                    }
                    let _ = job.response.send(result);
                }
            })
            .map_err(|_| RuntimeError::Unavailable)?;
        let device = match ready_receiver.recv_timeout(limits.startup_timeout) {
            Ok(result) => result?,
            Err(mpsc::RecvTimeoutError::Timeout) => {
                shutdown.store(true, Ordering::Release);
                return Err(RuntimeError::Timeout);
            }
            Err(mpsc::RecvTimeoutError::Disconnected) => return Err(RuntimeError::Unavailable),
        };
        Ok(Self {
            sender,
            shutdown,
            active,
            request_timeout: limits.request_timeout,
            device,
        })
    }

    pub fn effective_device(&self) -> Device {
        self.device
    }

    pub fn submit(
        &self,
        email: PreparedEmail,
        settings: Settings,
    ) -> Result<Request, RuntimeError> {
        if self.shutdown.load(Ordering::Acquire) {
            return Err(RuntimeError::Unavailable);
        }
        if email.subject_truncated()
            || email.body_truncated()
            || email.subject().len().saturating_add(email.body().len()) > MAX_MESSAGE_BYTES
        {
            return Err(RuntimeError::InputRejected);
        }
        let deadline = Instant::now()
            .checked_add(self.request_timeout)
            .ok_or(RuntimeError::InvalidLimits)?;
        let control = Control::new(deadline);
        let (response, receiver) = mpsc::sync_channel(1);
        let job = Job {
            email,
            settings,
            control: control.clone(),
            response,
        };
        self.sender.try_send(job).map_err(|error| match error {
            mpsc::TrySendError::Full(_) => RuntimeError::Busy,
            mpsc::TrySendError::Disconnected(_) => RuntimeError::Unavailable,
        })?;
        Ok(Request {
            receiver,
            control,
            deadline,
        })
    }
}
impl Drop for Runtime {
    fn drop(&mut self) {
        self.shutdown.store(true, Ordering::Release);
        if let Ok(active) = self.active.lock()
            && let Some(control) = active.as_ref()
        {
            control.cancel();
        }
    }
}
fn stopped(control: &Control) -> RuntimeError {
    if control.is_expired() {
        RuntimeError::Timeout
    } else {
        RuntimeError::Cancelled
    }
}

/// Dropping a request cancels it; waiting never blocks past its deadline.
pub struct Request {
    receiver: mpsc::Receiver<Result<Outcome, RuntimeError>>,
    control: Control,
    deadline: Instant,
}
impl Request {
    pub fn cancellation(&self) -> Control {
        self.control.clone()
    }
    pub fn cancel(&self) {
        self.control.cancel();
    }
    pub fn wait(self) -> Result<Outcome, RuntimeError> {
        loop {
            if self.control.should_stop() {
                return Err(stopped(&self.control));
            }
            let wait = self
                .deadline
                .saturating_duration_since(Instant::now())
                .min(Duration::from_millis(10));
            match self.receiver.recv_timeout(wait) {
                Ok(result) => {
                    return if self.control.should_stop() {
                        Err(stopped(&self.control))
                    } else {
                        result
                    };
                }
                Err(mpsc::RecvTimeoutError::Timeout) => continue,
                Err(mpsc::RecvTimeoutError::Disconnected) => return Err(RuntimeError::Unavailable),
            }
        }
    }
}
impl Drop for Request {
    fn drop(&mut self) {
        self.control.cancel();
    }
}

#[cfg(test)]
mod tests;
