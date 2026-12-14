// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

use std::{
    io,
    sync::Mutex,
    time::{Duration, Instant},
};

use axum::http::{HeaderMap, header};
use sha2::{Digest, Sha256};
use subtle::ConstantTimeEq;

use crate::ApiError;

const MIN_TOKEN_BYTES: usize = 32;
const MAX_TOKEN_BYTES: usize = 128;
const REQUEST_INTERVAL: Duration = Duration::from_millis(100);
pub(super) const BURST_REQUESTS: u32 = 32;

pub(super) struct Bearer([u8; 32]);

impl Bearer {
    pub(super) fn new(token: &str) -> io::Result<Self> {
        if !valid_token(token) {
            return Err(io::Error::new(
                io::ErrorKind::InvalidInput,
                "expected a 32 to 128 character base64url bearer token",
            ));
        }
        Ok(Self(Sha256::digest(token).into()))
    }

    fn matches(&self, headers: &HeaderMap) -> bool {
        let mut values = headers.get_all(header::AUTHORIZATION).iter();
        let Some(value) = values.next() else {
            return false;
        };
        if values.next().is_some() || value.len() > MAX_TOKEN_BYTES + 16 {
            return false;
        }
        let Some((scheme, token)) = value.to_str().ok().and_then(|value| value.split_once(' '))
        else {
            return false;
        };
        let token = token.trim_start_matches(' ');
        if !scheme.eq_ignore_ascii_case("Bearer") || !valid_token(token) {
            return false;
        }
        let digest: [u8; 32] = Sha256::digest(token).into();
        bool::from(self.0.ct_eq(&digest))
    }
}

fn valid_token(token: &str) -> bool {
    (MIN_TOKEN_BYTES..=MAX_TOKEN_BYTES).contains(&token.len())
        && token
            .bytes()
            .all(|byte| byte.is_ascii_alphanumeric() || matches!(byte, b'-' | b'_'))
}

pub(super) struct Gate {
    bearer: Bearer,
    next: Mutex<Instant>,
    #[cfg(test)]
    pub(super) clock: Box<dyn Fn() -> Instant + Send + Sync>,
}

impl Gate {
    pub(super) fn new(bearer: Option<Bearer>) -> io::Result<Self> {
        Ok(Self {
            bearer: bearer.ok_or_else(|| {
                io::Error::new(
                    io::ErrorKind::InvalidInput,
                    "a bearer token is required for HTTP classification",
                )
            })?,
            next: Mutex::new(Instant::now()),
            #[cfg(test)]
            clock: Box::new(Instant::now),
        })
    }

    pub(super) fn admit(&self, headers: &HeaderMap) -> Result<(), ApiError> {
        if !self.bearer.matches(headers) {
            return Err(ApiError::Unauthorized);
        }

        // A single virtual schedule implements the shared token bucket. The
        // lock is held for one clock read and update, never across an await.
        let mut next = self.next.lock().map_err(|_| ApiError::Unavailable)?;
        #[cfg(not(test))]
        let now = Instant::now();
        #[cfg(test)]
        let now = (self.clock)();
        if next.saturating_duration_since(now) > REQUEST_INTERVAL * (BURST_REQUESTS - 1) {
            return Err(ApiError::RateLimited);
        }
        *next = (*next).max(now) + REQUEST_INTERVAL;
        Ok(())
    }
}
