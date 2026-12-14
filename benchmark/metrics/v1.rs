// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

use crate::input::{GoldCase, Language, Prediction, Probability};
use fdemailclassifier_core::schema::{
    Assessment, Classification, Priority, Security, Status, SuggestedAction, Topic,
};
use serde::Serialize;
use std::collections::BTreeMap;

const TOPICS: [Topic; 12] = [
    Topic::Work,
    Topic::Personal,
    Topic::Finance,
    Topic::Shopping,
    Topic::Travel,
    Topic::Social,
    Topic::Newsletters,
    Topic::Marketing,
    Topic::Education,
    Topic::Health,
    Topic::Legal,
    Topic::Other,
];
const BINS: usize = 10;
const Z95: f64 = 1.959_963_984_540_054;

fn ratio(numerator: usize, denominator: usize) -> Option<f64> {
    (denominator != 0).then(|| numerator as f64 / denominator as f64)
}

fn rate(numerator: usize, denominator: usize) -> Rate {
    let fraction = ratio(numerator, denominator);
    let wilson_95 = fraction.map(|p| {
        let n = denominator as f64;
        let z2 = Z95 * Z95;
        let scale = 1.0 + z2 / n;
        let center = (p + z2 / (2.0 * n)) / scale;
        let radius = Z95 * ((p * (1.0 - p) + z2 / (4.0 * n)) / n).sqrt() / scale;
        [
            if numerator == 0 { 0.0 } else { center - radius },
            if numerator == denominator {
                1.0
            } else {
                center + radius
            },
        ]
    });
    Rate {
        numerator,
        denominator,
        fraction,
        wilson_95,
    }
}

#[derive(Serialize)]
struct Rate {
    numerator: usize,
    denominator: usize,
    fraction: Option<f64>,
    wilson_95: Option<[f64; 2]>,
}

#[derive(Default, Clone, Copy, Serialize)]
struct Confusion {
    tp: usize,
    fp: usize,
    tn: usize,
    #[serde(rename = "fn")]
    missed: usize,
}

impl Confusion {
    fn observe(&mut self, gold: bool, prediction: bool) {
        match (gold, prediction) {
            (true, true) => self.tp += 1,
            (false, true) => self.fp += 1,
            (false, false) => self.tn += 1,
            (true, false) => self.missed += 1,
        }
    }

    fn add(&mut self, other: Self) {
        self.tp += other.tp;
        self.fp += other.fp;
        self.tn += other.tn;
        self.missed += other.missed;
    }

    fn f1(self) -> Option<f64> {
        ratio(2 * self.tp, 2 * self.tp + self.fp + self.missed)
    }

    fn support(self) -> usize {
        self.tp + self.missed
    }
}

#[derive(Default, Serialize)]
struct DataStatus {
    classified: usize,
    unknown: usize,
    abstained: usize,
}

impl DataStatus {
    fn observe(&mut self, status: Status) {
        match status {
            Status::Classified => self.classified += 1,
            Status::Unknown => self.unknown += 1,
            Status::Abstained => self.abstained += 1,
        }
    }
}

#[derive(Serialize)]
struct Category {
    label: Topic,
    support: usize,
    f1: Option<f64>,
    confusion: Confusion,
    calibration: CalibrationReport,
}

#[derive(Serialize)]
struct TopicReport {
    prediction_status_on_assessed: DataStatus,
    coverage: Rate,
    micro_f1: Option<f64>,
    macro_f1_all_12: Option<f64>,
    macro_f1_gold_supported: Option<f64>,
    categories: Vec<Category>,
}

#[derive(Default, Clone, Copy)]
struct Bin {
    n: usize,
    total_ppm: u64,
    positives: usize,
}

#[derive(Default)]
struct Calibration {
    bins: [Bin; BINS],
    squared_error_ppm: u64,
}

impl Calibration {
    fn observe(&mut self, probability: Option<Probability>, gold: bool) {
        if let Some(Probability(ppm)) = probability {
            let bin = &mut self.bins[(ppm as usize / 100_000).min(BINS - 1)];
            bin.n += 1;
            bin.total_ppm += u64::from(ppm);
            bin.positives += usize::from(gold);
            let error = if gold { 1_000_000 - ppm } else { ppm };
            self.squared_error_ppm += u64::from(error).pow(2);
        }
    }

    fn report(self, assessed: usize) -> CalibrationReport {
        let scored: usize = self.bins.iter().map(|bin| bin.n).sum();
        let mut weighted_error = 0.0;
        let bins = self
            .bins
            .into_iter()
            .enumerate()
            .map(|(index, bin)| {
                let mean_probability =
                    (bin.n != 0).then(|| bin.total_ppm as f64 / (bin.n as f64 * 1e6));
                let observed_frequency = ratio(bin.positives, bin.n);
                if let Some((mean, observed)) = mean_probability.zip(observed_frequency) {
                    weighted_error += (mean - observed).abs() * bin.n as f64;
                }
                ReliabilityBin {
                    lower_ppm_inclusive: index * 100_000,
                    upper_ppm: (index + 1) * 100_000,
                    n: bin.n,
                    mean_probability,
                    observed_frequency,
                }
            })
            .collect();
        CalibrationReport {
            assessed,
            scored,
            status: if scored == 0 {
                "unavailable_no_assessed_probabilities"
            } else {
                "computed"
            },
            brier: (scored != 0).then(|| self.squared_error_ppm as f64 / (scored as f64 * 1e12)),
            ece: (scored != 0).then(|| weighted_error / scored as f64),
            bins,
        }
    }
}

#[derive(Serialize)]
struct ReliabilityBin {
    lower_ppm_inclusive: usize,
    upper_ppm: usize,
    n: usize,
    mean_probability: Option<f64>,
    observed_frequency: Option<f64>,
}

#[derive(Serialize)]
struct CalibrationReport {
    assessed: usize,
    scored: usize,
    status: &'static str,
    brier: Option<f64>,
    ece: Option<f64>,
    bins: Vec<ReliabilityBin>,
}

#[derive(Serialize)]
struct SecurityReport {
    label: &'static str,
    gold_unknown: usize,
    gold_clear: usize,
    gold_flagged: usize,
    unresolved_gold_clear: usize,
    unresolved_gold_flagged: usize,
    decided_confusion: Confusion,
    false_positive_rate_decided_clear: Rate,
    false_positive_bounds_all_clear: [Option<f64>; 2],
    calibration: CalibrationReport,
}

struct SecurityCounts {
    unknown: usize,
    clear: usize,
    flagged: usize,
    unresolved_clear: usize,
    unresolved_flagged: usize,
    confusion: Confusion,
    calibration: Calibration,
}

impl SecurityCounts {
    fn new() -> Self {
        Self {
            unknown: 0,
            clear: 0,
            flagged: 0,
            unresolved_clear: 0,
            unresolved_flagged: 0,
            confusion: Confusion::default(),
            calibration: Calibration::default(),
        }
    }

    fn observe(&mut self, gold: Assessment, pred: Assessment, probability: Option<Probability>) {
        match gold {
            Assessment::Unknown => {
                self.unknown += 1;
                return;
            }
            Assessment::Clear => {
                self.clear += 1;
                self.unresolved_clear += usize::from(pred == Assessment::Unknown);
            }
            Assessment::Flagged => {
                self.flagged += 1;
                self.unresolved_flagged += usize::from(pred == Assessment::Unknown);
            }
        }
        let flagged = gold == Assessment::Flagged;
        self.calibration.observe(probability, flagged);
        if pred != Assessment::Unknown {
            self.confusion.observe(flagged, pred == Assessment::Flagged);
        }
    }

    fn report(self, label: &'static str) -> SecurityReport {
        SecurityReport {
            label,
            gold_unknown: self.unknown,
            gold_clear: self.clear,
            gold_flagged: self.flagged,
            unresolved_gold_clear: self.unresolved_clear,
            unresolved_gold_flagged: self.unresolved_flagged,
            decided_confusion: self.confusion,
            false_positive_rate_decided_clear: rate(
                self.confusion.fp,
                self.clear - self.unresolved_clear,
            ),
            false_positive_bounds_all_clear: [
                ratio(self.confusion.fp, self.clear),
                ratio(self.confusion.fp + self.unresolved_clear, self.clear),
            ],
            calibration: self.calibration.report(self.clear + self.flagged),
        }
    }
}

fn security_fields(security: &Security) -> [Assessment; 3] {
    [security.spam, security.phishing, security.malware]
}

const PRIORITIES: [Priority; 5] = [
    Priority::Unknown,
    Priority::Low,
    Priority::Normal,
    Priority::High,
    Priority::Urgent,
];
const ACTIONS: [SuggestedAction; 4] = [
    SuggestedAction::None,
    SuggestedAction::Review,
    SuggestedAction::Reply,
    SuggestedAction::Archive,
];

#[derive(Serialize)]
struct Matrix<L: Serialize> {
    labels: Vec<L>,
    rows_gold_columns_predicted: Vec<Vec<usize>>,
    gold_unassessed: usize,
    prediction_unresolved_on_assessed: usize,
}

impl<L: Copy + PartialEq + Serialize> Matrix<L> {
    fn new(labels: &[L]) -> Self {
        Self {
            labels: labels.to_vec(),
            rows_gold_columns_predicted: vec![vec![0; labels.len() + 1]; labels.len()],
            gold_unassessed: 0,
            prediction_unresolved_on_assessed: 0,
        }
    }

    fn observe(&mut self, gold: Option<L>, predicted: Option<L>) {
        let Some(gold) = gold else {
            self.gold_unassessed += 1;
            return;
        };
        let row = self
            .labels
            .iter()
            .position(|label| *label == gold)
            .expect("canonical label");
        let column = predicted
            .and_then(|value| self.labels.iter().position(|label| *label == value))
            .unwrap_or(self.labels.len());
        self.prediction_unresolved_on_assessed += usize::from(predicted.is_none());
        self.rows_gold_columns_predicted[row][column] += 1;
    }
}

#[derive(Serialize)]
struct Timing {
    status: &'static str,
    scenarios_with_measurements: usize,
    mean_us: Option<f64>,
    min_us: Option<u64>,
    p50_us: Option<u64>,
    p95_us: Option<u64>,
    max_us: Option<u64>,
}

impl Timing {
    fn summarize(mut values: Vec<u64>) -> Self {
        values.sort_unstable();
        let n = values.len();
        let quantile = |percent: usize| (n != 0).then(|| values[(n * percent).div_ceil(100) - 1]);
        Self {
            status: if n == 0 {
                "unavailable_no_measurements"
            } else {
                "bound_timing_values"
            },
            scenarios_with_measurements: n,
            mean_us: (n != 0).then(|| values.iter().sum::<u64>() as f64 / n as f64),
            min_us: values.first().copied(),
            p50_us: quantile(50),
            p95_us: quantile(95),
            max_us: values.last().copied(),
        }
    }
}

#[derive(Serialize)]
pub struct Metrics {
    case_count: usize,
    language_counts: BTreeMap<Language, usize>,
    topic_gold_status: DataStatus,
    topics: TopicReport,
    priority_confusion: Matrix<Priority>,
    action_confusion: Matrix<SuggestedAction>,
    security: Vec<SecurityReport>,
    timing: Timing,
}

pub fn summarize(rows: impl IntoIterator<Item = (GoldCase, Prediction, Language)>) -> Metrics {
    let mut total_cases = 0;
    let mut language_counts = BTreeMap::new();
    let mut gold_status = DataStatus::default();
    let mut assessed_status = DataStatus::default();
    let mut topic_confusion = [Confusion::default(); 12];
    let mut topic_calibration: [Calibration; 12] = std::array::from_fn(|_| Calibration::default());
    let mut priority = Matrix::new(&PRIORITIES[1..]);
    let mut action = Matrix::new(&ACTIONS);
    let mut security = std::array::from_fn::<_, 3, _>(|_| SecurityCounts::new());
    let mut timings = Vec::new();

    for (truth, pred, language) in rows {
        total_cases += 1;
        *language_counts.entry(language).or_insert(0) += 1;
        let gold = truth.annotation;
        let Classification {
            status,
            topics,
            priority: predicted_priority,
            security: predicted_security,
            suggested_action,
            ..
        } = pred.classification.0.into();
        let probabilities = pred.probabilities.as_ref().map(|record| &record.0);
        gold_status.observe(gold.status);
        if gold.status == Status::Classified {
            assessed_status.observe(status);
            for (index, label) in TOPICS.iter().enumerate() {
                let present = gold.topics.contains(label);
                topic_confusion[index].observe(present, topics.contains(label));
                let probability =
                    probabilities.and_then(|row| row.topics.map(|values| values[index]));
                topic_calibration[index].observe(probability, present);
            }
        }
        priority.observe(
            (gold.priority != Priority::Unknown).then_some(gold.priority),
            (predicted_priority != Priority::Unknown).then_some(predicted_priority),
        );
        action.observe(
            truth.action_assessed.then_some(gold.suggested_action),
            (status == Status::Classified).then_some(suggested_action),
        );
        let gold_security = security_fields(&gold.security);
        let predicted_security = security_fields(&predicted_security);
        let security_probabilities = probabilities.map(|row| row.security()).unwrap_or_default();
        for index in 0..3 {
            security[index].observe(
                gold_security[index],
                predicted_security[index],
                security_probabilities[index],
            );
        }
        timings.extend(pred.elapsed_us);
    }
    let assessed = gold_status.classified;
    let mut pooled = Confusion::default();
    let mut all_f1 = 0.0;
    let mut supported_f1 = 0.0;
    let mut supported = 0;
    let categories = TOPICS
        .into_iter()
        .zip(topic_confusion)
        .zip(topic_calibration)
        .map(|((label, confusion), calibration)| {
            pooled.add(confusion);
            let support = confusion.support();
            let f1 = confusion.f1();
            all_f1 += f1.unwrap_or(0.0);
            if support != 0 {
                supported += 1;
                supported_f1 += f1.unwrap_or(0.0);
            }
            Category {
                label,
                support,
                f1,
                confusion,
                calibration: calibration.report(assessed),
            }
        })
        .collect();

    Metrics {
        case_count: total_cases,
        language_counts,
        topic_gold_status: gold_status,
        topics: TopicReport {
            coverage: rate(assessed_status.classified, assessed),
            prediction_status_on_assessed: assessed_status,
            micro_f1: pooled.f1(),
            macro_f1_all_12: (assessed != 0).then_some(all_f1 / 12.0),
            macro_f1_gold_supported: (supported != 0).then(|| supported_f1 / supported as f64),
            categories,
        },
        priority_confusion: priority,
        action_confusion: action,
        security: ["spam", "phishing", "malware"]
            .into_iter()
            .zip(security)
            .map(|(label, counts)| counts.report(label))
            .collect(),
        timing: Timing::summarize(timings),
    }
}
