//! Internal quantized request binding. This is not a use or publication grant.
use super::*;
use crate::models::selected::use_authority::SignedUseInputs;

fn quantized_input_digest(email: &PreparedEmail) -> Option<[u8; 32]> {
    if email.subject_truncated()
        || email.body_truncated()
        || email.subject().len().saturating_add(email.body().len()) > MAX_MESSAGE_BYTES
    {
        return None;
    }
    let mut hash = Sha256::new();
    hash.update(b"fdec-quantized-request-input/v1\0");
    for text in [email.subject(), email.body()] {
        hash.update((text.len() as u64).to_be_bytes());
        hash.update(text.as_bytes());
    }
    Some(hash.finalize().into())
}

/// A separate quantized request. Its channel is never used by F16 results.
pub(crate) struct QuantizedRequest {
    receiver: Option<mpsc::Receiver<Result<QuantizedWorkerOutput, SharedRequestError>>>,
    control: Control,
    deadline: Instant,
    marker: Arc<()>,
    input_digest: [u8; 32],
    receipt_taken: bool,
    pid: u32,
}

pub(crate) struct QuantizedRequestReceipt {
    marker: Arc<()>,
    pid: u32,
}

pub(crate) struct QuantizedBoundClassification {
    classification: Classification,
    identity: Arc<QuantizedExecutionIdentity>,
    marker: Arc<()>,
    input_digest: [u8; 32],
    pid: u32,
}

pub(crate) struct QuantizedReceiptBoundClassification {
    result: QuantizedBoundClassification,
}

/// A bounded verification request on the original worker. It owns no model.
pub(crate) struct QuantizedRecheckRequest {
    receiver: Option<mpsc::Receiver<Result<(), RuntimeError>>>,
    control: Control,
    deadline: Instant,
    pid: u32,
}

impl SelectedRuntime {
    /// Submit only to the same-process shared worker. The worker itself supplies
    /// the opaque identity in its successful response, not the submitter.
    #[allow(dead_code)]
    pub(crate) fn submit_quantized_bound(
        &self,
        email: PreparedEmail,
        settings: Settings,
        strict_context: bool,
    ) -> Result<QuantizedRequest, RuntimeError> {
        let pid = std::process::id();
        if self.shared_origin_pid != Some(pid)
            || self
                .shutdown
                .as_ref()
                .is_none_or(|value| value.load(Ordering::Acquire))
        {
            return Err(RuntimeError::Unavailable);
        }
        let digest = quantized_input_digest(&email).ok_or(RuntimeError::InputRejected)?;
        let deadline = Instant::now()
            .checked_add(self.request_timeout)
            .ok_or(RuntimeError::InvalidLimits)?;
        let control = Control::new(deadline);
        let (response, receiver) = mpsc::sync_channel(1);
        self.sender
            .as_ref()
            .ok_or(RuntimeError::Unavailable)?
            .try_send(SelectedCommand::Classify(SelectedJob {
                email,
                settings,
                control: control.clone(),
                strict_context,
                response: SelectedJobResponse::Quantized(response),
            }))
            .map_err(|error| match error {
                mpsc::TrySendError::Full(_) => RuntimeError::Busy,
                mpsc::TrySendError::Disconnected(_) => RuntimeError::Unavailable,
            })?;
        Ok(QuantizedRequest {
            receiver: Some(receiver),
            control,
            deadline,
            marker: Arc::new(()),
            input_digest: digest,
            receipt_taken: false,
            pid,
        })
    }
}

#[allow(dead_code)]
impl QuantizedRequest {
    pub(crate) fn take_receipt(&mut self) -> Option<QuantizedRequestReceipt> {
        if self.pid != std::process::id() || self.receipt_taken {
            return None;
        }
        self.receipt_taken = true;
        Some(QuantizedRequestReceipt {
            marker: Arc::clone(&self.marker),
            pid: self.pid,
        })
    }

    pub(crate) fn cancellation_handle(&self) -> Option<SelectedCancellationHandle> {
        (self.pid == std::process::id()).then(|| SelectedCancellationHandle {
            control: self.control.clone(),
        })
    }

    pub(crate) fn wait(self) -> Result<QuantizedBoundClassification, SharedRequestError> {
        if self.pid != std::process::id() {
            return Err(RuntimeError::Unavailable.into());
        }
        let receiver = self.receiver.as_ref().ok_or(RuntimeError::Unavailable)?;
        loop {
            if self.control.should_stop() {
                return Err(stopped(&self.control).into());
            }
            let timeout = self
                .deadline
                .saturating_duration_since(Instant::now())
                .min(Duration::from_millis(10));
            match receiver.recv_timeout(timeout) {
                Ok(result) => {
                    if self.control.should_stop() {
                        return Err(stopped(&self.control).into());
                    }
                    let output = result?;
                    let value = output.outcome;
                    let classification = classifier::compose_selected_profile(
                        value.general_available().then_some(&value.general),
                        Some(value.spam),
                        Some(value.phishing),
                    )
                    .ok_or(RuntimeError::ClassificationFailed)?;
                    if self.control.should_stop() {
                        return Err(stopped(&self.control).into());
                    }
                    return Ok(QuantizedBoundClassification {
                        classification,
                        identity: output.identity,
                        marker: Arc::clone(&self.marker),
                        input_digest: self.input_digest,
                        pid: self.pid,
                    });
                }
                Err(mpsc::RecvTimeoutError::Timeout) => continue,
                Err(mpsc::RecvTimeoutError::Disconnected) => {
                    return Err(RuntimeError::Unavailable.into());
                }
            }
        }
    }
}

impl Drop for QuantizedRequest {
    fn drop(&mut self) {
        if self.pid != std::process::id() {
            // Do not touch an inherited channel's possibly locked state.
            if let Some(receiver) = self.receiver.take() {
                std::mem::forget(receiver);
            }
        } else {
            self.control.cancel();
        }
    }
}

#[allow(dead_code)]
impl QuantizedRequestReceipt {
    pub(crate) fn bind(
        self,
        result: QuantizedBoundClassification,
        input: &PreparedEmail,
    ) -> Result<QuantizedReceiptBoundClassification, RuntimeError> {
        if self.pid != std::process::id() || result.pid != self.pid {
            return Err(RuntimeError::Unavailable);
        }
        if !Arc::ptr_eq(&self.marker, &result.marker)
            || quantized_input_digest(input) != Some(result.input_digest)
        {
            return Err(RuntimeError::InputRejected);
        }
        Ok(QuantizedReceiptBoundClassification { result })
    }
}

#[allow(dead_code)]
impl QuantizedReceiptBoundClassification {
    pub(crate) fn classification(&self) -> Result<&Classification, RuntimeError> {
        if self.result.pid != std::process::id() {
            return Err(RuntimeError::Unavailable);
        }
        Ok(&self.result.classification)
    }

    /// Ask the same worker to recheck its retained candidate using two fresh
    /// host observations. Success is point-in-time, not publication authority.
    pub(crate) fn begin_worker_recheck(
        &self,
        runtime: &SelectedRuntime,
    ) -> Result<QuantizedRecheckRequest, RuntimeError> {
        let pid = std::process::id();
        if self.result.pid != pid
            || runtime.shared_origin_pid != Some(pid)
            || runtime
                .shutdown
                .as_ref()
                .is_none_or(|value| value.load(Ordering::Acquire))
        {
            return Err(RuntimeError::Unavailable);
        }
        let deadline = Instant::now()
            .checked_add(runtime.request_timeout)
            .ok_or(RuntimeError::InvalidLimits)?;
        let control = Control::new(deadline);
        let (response, receiver) = mpsc::sync_channel(1);
        runtime
            .sender
            .as_ref()
            .ok_or(RuntimeError::Unavailable)?
            .try_send(SelectedCommand::Recheck(QuantizedRecheckJob {
                expected: Arc::clone(&self.result.identity),
                control: control.clone(),
                response,
            }))
            .map_err(|error| match error {
                mpsc::TrySendError::Full(_) => RuntimeError::Busy,
                mpsc::TrySendError::Disconnected(_) => RuntimeError::Unavailable,
            })?;
        Ok(QuantizedRecheckRequest {
            receiver: Some(receiver),
            control,
            deadline,
            pid,
        })
    }

    /// A comparison always rechecks the supplied candidate and both uses. The
    /// host still owns issuer trust, clock, antirollback and publication.
    pub(crate) fn recheck_candidate(
        &self,
        candidate: &mut QuantizedPrepared,
        original: &SignedUseInputs<'_>,
        derivative: &SignedUseInputs<'_>,
    ) -> Result<(), RegistryError> {
        if self.result.pid != std::process::id() {
            return Err(RegistryError::Unavailable);
        }
        candidate.recheck_identity(original, derivative, &self.result.identity)
    }
}

#[allow(dead_code)]
impl QuantizedRecheckRequest {
    pub(crate) fn cancellation_handle(&self) -> Option<SelectedCancellationHandle> {
        (self.pid == std::process::id()).then(|| SelectedCancellationHandle {
            control: self.control.clone(),
        })
    }

    pub(crate) fn wait(self) -> Result<(), RuntimeError> {
        if self.pid != std::process::id() {
            return Err(RuntimeError::Unavailable);
        }
        let receiver = self.receiver.as_ref().ok_or(RuntimeError::Unavailable)?;
        loop {
            if self.control.should_stop() {
                return Err(stopped(&self.control));
            }
            let timeout = self
                .deadline
                .saturating_duration_since(Instant::now())
                .min(Duration::from_millis(10));
            match receiver.recv_timeout(timeout) {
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

impl Drop for QuantizedRecheckRequest {
    fn drop(&mut self) {
        if self.pid != std::process::id() {
            if let Some(receiver) = self.receiver.take() {
                std::mem::forget(receiver);
            }
        } else {
            self.control.cancel();
        }
    }
}
