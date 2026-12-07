//! Fail-closed local elapsed-time fence for trusted host observations.
use std::io::Read;

fn parse_uptime(text: &str) -> Option<u64> {
    let mut fields = text.split_whitespace();
    let first = fields.next()?;
    let idle = fields.next()?;
    if fields.next().is_some() || !idle.bytes().all(|b| b.is_ascii_digit() || b == b'.') {
        return None;
    }
    let (seconds, fraction) = first.split_once('.')?;
    if seconds.is_empty()
        || fraction.len() != 2
        || !seconds.bytes().all(|b| b.is_ascii_digit())
        || !fraction.bytes().all(|b| b.is_ascii_digit())
    {
        return None;
    }
    seconds
        .parse::<u64>()
        .ok()?
        .checked_mul(100)?
        .checked_add(fraction.parse().ok()?)
}

/// Linux uptime includes suspend. It is not independently trusted UTC and
/// does not prove that external time elapsed while an entire VM was paused.
pub(super) fn boot_centiseconds() -> Option<u64> {
    let mut text = String::new();
    std::fs::File::open("/proc/uptime")
        .ok()?
        .take(128)
        .read_to_string(&mut text)
        .ok()?;
    parse_uptime(&text)
}

pub(super) struct TimeFence {
    anchor_ticks: u64,
    anchor_now_centis: u128,
    last_ticks: u64,
    last_now: u64,
    last_host_now: u64,
    floors: [u64; 2],
    pid: u32,
}

impl TimeFence {
    pub(super) fn new(now: [u64; 2], floors: [u64; 2], ticks: u64, pid: u32) -> Option<Self> {
        if now[0] != now[1] || pid == 0 {
            return None;
        }
        // The host gives integral seconds and /proc/uptime has centisecond
        // precision. One extra second makes the local bound conservative.
        let upper_now = now[0].checked_add(1)?;
        Some(Self {
            anchor_ticks: ticks,
            anchor_now_centis: u128::from(upper_now) * 100,
            last_ticks: ticks,
            last_now: upper_now,
            last_host_now: now[0],
            floors,
            pid,
        })
    }

    pub(super) fn advance(&mut self, ticks: u64, pid: u32) -> Option<u64> {
        if self.pid != pid || ticks < self.last_ticks {
            return None;
        }
        let elapsed = ticks.checked_sub(self.anchor_ticks)?;
        let upper_centis = self.anchor_now_centis.checked_add(u128::from(elapsed))?;
        let now = u64::try_from(upper_centis.checked_add(99)? / 100).ok()?;
        if now < self.last_now {
            return None;
        }
        self.last_ticks = ticks;
        self.last_now = now;
        Some(now)
    }

    pub(super) fn replace(
        &mut self,
        now: [u64; 2],
        floors: [u64; 2],
        ticks: u64,
        pid: u32,
    ) -> Option<()> {
        let current = self.advance(ticks, pid)?;
        let host_upper = now[0].checked_add(1)?;
        if now[0] != now[1]
            || now[0] < self.last_host_now
            || floors[0] < self.floors[0]
            || floors[1] < self.floors[1]
        {
            return None;
        }
        let continuous = self
            .anchor_now_centis
            .checked_add(u128::from(ticks.checked_sub(self.anchor_ticks)?))?;
        let host_centis = u128::from(host_upper) * 100;
        if host_centis > continuous {
            self.anchor_ticks = ticks;
            self.anchor_now_centis = host_centis;
        }
        self.last_ticks = ticks;
        self.last_now = current.max(host_upper);
        self.last_host_now = now[0];
        self.floors = floors;
        Some(())
    }
}

#[cfg(test)]
mod tests {
    use super::{TimeFence, parse_uptime};

    #[test]
    fn uptime_parser_is_bounded_and_exact() {
        assert_eq!(parse_uptime("123.45 67.89\n"), Some(12345));
        for value in [
            "",
            "1.2 0.00",
            "-1.00 0.00",
            "1.000 0.00",
            "1.00",
            "1.00 0.00 extra",
            "18446744073709551615.00 0.00",
        ] {
            assert_eq!(parse_uptime(value), None);
        }
    }

    #[test]
    fn elapsed_time_is_conservative_and_rejects_rollback_and_fork() {
        let mut f = TimeFence::new([100, 100], [3, 5], 1000, 7).unwrap();
        assert_eq!(f.advance(1000, 7), Some(101));
        assert_eq!(f.advance(1001, 7), Some(102));
        assert_eq!(f.advance(1100, 7), Some(102));
        assert_eq!(f.advance(1101, 7), Some(103));
        assert_eq!(f.advance(1100, 7), None);
        assert_eq!(f.advance(1102, 8), None);
        assert_eq!(f.advance(1000 + 24 * 60 * 60 * 100, 7), Some(86501));
    }

    #[test]
    fn updates_cannot_rollback_time_or_either_revision_floor() {
        assert!(TimeFence::new([100, 101], [0, 0], 0, 1).is_none());
        let mut f = TimeFence::new([100, 100], [3, 5], 0, 1).unwrap();
        assert!(f.replace([100, 100], [3, 5], 1, 1).is_some());
        assert_eq!(f.advance(1, 1), Some(102));
        assert!(f.replace([99, 99], [3, 5], 1, 1).is_none());
        assert!(f.replace([101, 102], [3, 5], 1, 1).is_none());
        assert!(f.replace([101, 101], [2, 5], 1, 1).is_none());
        assert!(f.replace([101, 101], [3, 4], 1, 1).is_none());
        assert!(f.replace([101, 101], [3, 5], 1, 1).is_some());
        assert_eq!(f.advance(101, 1), Some(103));
    }

    #[test]
    fn overflow_and_missing_origin_fail_closed() {
        assert!(TimeFence::new([0, 0], [0, 0], 0, 0).is_none());
        assert!(TimeFence::new([u64::MAX, u64::MAX], [0, 0], 0, 1).is_none());
        let mut f = TimeFence::new([u64::MAX - 1, u64::MAX - 1], [0, 0], 0, 1).unwrap();
        assert_eq!(f.advance(1, 1), None);
        let mut f = TimeFence::new([0, 0], [0, 0], 0, 1).unwrap();
        assert_eq!(f.advance(u64::MAX, 1), Some(u64::MAX / 100 + 2));
    }

    #[test]
    fn frequent_updates_do_not_accumulate_rounding_or_reduce_the_bound() {
        let mut f = TimeFence::new([100, 100], [3, 5], 0, 7).unwrap();
        for tick in 1..=1000 {
            assert!(f.replace([100, 100], [3, 5], tick, 7).is_some());
            assert_eq!(f.advance(tick, 7), Some(101 + (tick + 99) / 100));
        }
        assert!(f.replace([120, 120], [3, 5], 1000, 7).is_some());
        assert_eq!(f.advance(1000, 7), Some(121));
        assert_eq!(f.advance(1001, 7), Some(122));
    }
}
