// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

use std::{
    sync::{Arc, Mutex},
    time::{Duration, Instant},
};

/// A classification scheduler snapshot, counted per HTTP request.
/// A batch, including all of its items, occupies one job.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct JobMetrics {
    pub active: usize,
    pub queued: usize,
    pub succeeded: u64,
    pub failed: u64,
    pub rejected: u64,
    pub cancelled_while_queued: u64,
    pub cancelled_while_active: u64,
    pub total_queue_time: Duration,
    pub total_active_time: Duration,
}

/// A read-only in-process handle to fixed aggregate counters for one service.
/// It holds no request data or request identifiers.
#[derive(Clone, Default)]
pub struct ServiceMetrics(Arc<Mutex<JobMetrics>>);

impl ServiceMetrics {
    pub fn snapshot(&self) -> JobMetrics {
        *self.0.lock().unwrap_or_else(|error| error.into_inner())
    }

    fn update(&self, update: impl FnOnce(&mut JobMetrics)) {
        update(&mut self.0.lock().unwrap_or_else(|error| error.into_inner()));
    }

    pub(super) fn rejected(&self) {
        self.update(|m| m.rejected = m.rejected.saturating_add(1));
    }

    pub(super) fn observe(&self, phase: Phase) -> Observation<'_> {
        self.update(|m| match phase {
            Phase::Queued => m.queued += 1,
            Phase::Active => m.active += 1,
        });
        Observation {
            metrics: self,
            phase,
            since: Instant::now(),
            succeeded: None,
        }
    }
}

pub(super) enum Phase {
    Queued,
    Active,
}

pub(super) struct Observation<'a> {
    metrics: &'a ServiceMetrics,
    phase: Phase,
    since: Instant,
    succeeded: Option<bool>,
}

impl Observation<'_> {
    pub(super) fn start(&mut self) {
        let now = Instant::now();
        self.metrics.update(|m| {
            m.queued -= 1;
            m.active += 1;
            m.total_queue_time = m.total_queue_time.saturating_add(now - self.since);
        });
        self.phase = Phase::Active;
        self.since = now;
    }

    pub(super) fn finish(&mut self, succeeded: bool) {
        self.succeeded = Some(succeeded);
    }
}

impl Drop for Observation<'_> {
    fn drop(&mut self) {
        let elapsed = self.since.elapsed();
        self.metrics.update(|m| {
            let count = match self.phase {
                Phase::Queued => {
                    m.queued -= 1;
                    m.total_queue_time = m.total_queue_time.saturating_add(elapsed);
                    &mut m.cancelled_while_queued
                }
                Phase::Active => {
                    m.active -= 1;
                    m.total_active_time = m.total_active_time.saturating_add(elapsed);
                    match self.succeeded {
                        Some(true) => &mut m.succeeded,
                        Some(false) => &mut m.failed,
                        None => &mut m.cancelled_while_active,
                    }
                }
            };
            *count = count.saturating_add(1);
        });
    }
}
