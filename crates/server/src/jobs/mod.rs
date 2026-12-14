// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

use std::future::Future;

use tokio::sync::{Semaphore, SemaphorePermit};

use super::{
    ApiError,
    metrics::{Observation, Phase, ServiceMetrics},
};

pub(super) const ACTIVE_JOBS: usize = 2;
pub(super) const WAITING_JOBS: usize = 4;

pub(super) struct Scheduler {
    running: Semaphore,
    waiting: Semaphore,
    metrics: ServiceMetrics,
}

impl Scheduler {
    pub(super) fn new(metrics: ServiceMetrics) -> Self {
        Self {
            running: Semaphore::new(ACTIVE_JOBS),
            waiting: Semaphore::new(WAITING_JOBS),
            metrics,
        }
    }

    pub(super) async fn run<T>(
        &self,
        work: impl Future<Output = Result<T, ApiError>>,
    ) -> Result<T, ApiError> {
        // The handler owns both the permit and the work future. A dropped
        // connection drops the awaited SDK future, which signals cancellation.
        let (_permit, mut observation) = self.admit().await?;
        let result = work.await;
        observation.finish(result.is_ok());
        result
    }

    async fn admit(&self) -> Result<(SemaphorePermit<'_>, Observation<'_>), ApiError> {
        if let Ok(permit) = self.running.try_acquire() {
            return Ok((permit, self.metrics.observe(Phase::Active)));
        }

        let Ok(_waiting) = self.waiting.try_acquire() else {
            self.metrics.rejected();
            return Err(ApiError::Busy);
        };
        let mut observation = self.metrics.observe(Phase::Queued);
        // Both semaphores are private and are never closed.
        let permit = self.running.acquire().await.expect("open semaphore");
        observation.start();
        Ok((permit, observation))
    }
}
