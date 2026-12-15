"""Generate a local coverage report from the versioned roster and evaluator v1."""
from hashlib import sha256
import json
from pathlib import Path
import re
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import evaluate
from ingest_dataset import reject_links, strict_json
from local_model import PROFILE
import metric_oracle

ROSTER = Path(__file__).with_name("roster-v1.json")
ROSTER_SHA256 = "dbdac6a8c28c786f7d34c32b68123cb0e077bc251e78a0a9014d0623a1c6c7d0"
HEX = re.compile(r"[0-9a-f]{64}")
MAX_REPORT_BYTES = 16 * 1024 * 1024

# Keys are (exact evaluator artifact SHA-256, exact roster tag). Values are
# accepted independent quality-decision SHA-256s under an approved policy.
# No qualifying decisions or per-language acceptance thresholds exist in v1.
REVIEWED_QUALITY_DECISIONS = {}


def roster():
    raw = ROSTER.read_bytes()
    if sha256(raw).hexdigest() != ROSTER_SHA256:
        raise ValueError("language_roster_identity_mismatch")
    return strict_json(raw.decode("utf-8"))["languages"]


def read_artifact(path, limit):
    path = reject_links(path)
    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError("invalid_evaluation_artifact")
    with path.open("rb") as handle:
        raw = handle.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("evaluation_artifact_too_large")
    return raw


def measurement(path, trusted_pin):
    if not isinstance(trusted_pin, str) or not HEX.fullmatch(trusted_pin):
        raise ValueError("invalid_evaluation_pin")
    raw = read_artifact(path / "metrics.json", MAX_REPORT_BYTES)
    if sha256(raw).hexdigest() != trusted_pin:
        raise ValueError("evaluation_identity_mismatch")
    receipt = strict_json(read_artifact(path / "receipt.json", 1024).decode("utf-8"))
    if receipt != {"schema": "fdec-baseline-receipt/v1", "report_file": "metrics.json",
                   "report_sha256": trusted_pin}:
        raise ValueError("invalid_evaluation_receipt")
    value = strict_json(raw.decode("utf-8"))
    profile = PROFILE.read_bytes().replace(b"\r\n", b"\n")
    model = json.loads(profile)
    if (
        value["schema"] != "fdec-multilabel-report/v1"
        or value["scope"] != "admitted-stock-model-held-out-evaluation"
        or value["actual_model_executed"] is not True
        or value["public_artifact_release_approved"] is not False
        or value["implementation_sha256"] != evaluate.implementation_hash()
        or value["prompt_sha256"] != evaluate.PROMPT_SHA256
        or any(value["model"][key] != model[key] for key in ("model_id", "revision"))
        or value["model"]["profile_sha256"] != sha256(profile).hexdigest()
    ):
        raise ValueError("incompatible_language_evaluation")
    for field in ("inventory_sha256", "consent_sha256", "split_receipt_sha256",
                  "annotations_sha256", "review_sha256"):
        if not HEX.fullmatch(value[field]):
            raise ValueError("invalid_evaluation_provenance")
    return metrics_by_language(value["metrics"])


def metrics_by_language(metrics):
    if metrics["schema"] != "fdec-multilabel-metrics/v1":
        raise ValueError("invalid_language_metrics")
    sections = metrics["by_language"]
    if not isinstance(sections, dict) or not sections:
        raise ValueError("invalid_language_metrics")
    result = {}
    for tag, section in sections.items():
        rows = section["rows"]
        if type(rows) is not int or rows < 1:
            raise ValueError("invalid_language_row_count")
        topics = section["topics"]
        eligible, decided = topics["eligible_rows"], topics["decided_rows"]
        if any(type(n) is not int for n in (eligible, decided)) or not 0 <= decided <= eligible <= rows:
            raise ValueError("invalid_language_topic_counts")
        micro_f1 = topics["micro_f1"]
        if micro_f1 is not None and (type(micro_f1) not in (int, float) or not 0 <= micro_f1 <= 1):
            raise ValueError("invalid_language_metric")
        if bool(eligible) != (micro_f1 is not None):
            raise ValueError("invalid_language_metric")
        result[tag] = dict(rows=rows, topic_eligible_rows=eligible,
                           topic_decided_rows=decided, topic_micro_f1=micro_f1)
    if sum(section["rows"] for section in result.values()) != metrics["overall"]["rows"]:
        raise ValueError("invalid_evaluation_total")
    return result


def build_report(languages, measurements, kind, evidence_sha256):
    unlisted = set(measurements) - {entry["tag"] for entry in languages}
    if unlisted:
        raise ValueError("language_outside_exact_roster")
    rows = []
    for entry in languages:
        tag = entry["tag"]
        sample = measurements.get(tag)
        review = None
        status = "unsupported"
        reason = "no_admitted_measurement"
        if sample is not None and kind == "software_fixture":
            reason = "software_fixture_only"
        if sample is not None and kind == "measured":
            review = REVIEWED_QUALITY_DECISIONS.get((evidence_sha256, tag))
            status = "verified" if review else "experimental"
            reason = "independent_quality_decision" if review else "no_accepted_quality_decision"
        rows.append(dict(tag=tag, status=status, reason=reason, metrics=sample,
                         quality_decision_sha256=review))
    counts = {status: sum(row["status"] == status for row in rows)
              for status in ("unsupported", "experimental", "verified")}
    return dict(schema="fdec-language-quality-report/v1", roster_sha256=ROSTER_SHA256,
                evidence_kind=kind, evidence_sha256=evidence_sha256,
                public_artifact_release_approved=False, counts=counts, languages=rows)


def main(argv=None):
    parser = evaluate.Parser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--software-fixture", action="store_true")
    source.add_argument("--evaluation-dir", type=Path)
    parser.add_argument("--trusted-evaluation-sha256")
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if bool(args.evaluation_dir) != (args.trusted_evaluation_sha256 is not None):
            raise ValueError("evaluation_directory_and_pin_required")
        languages = roster()
        if args.evaluation_dir:
            pin = args.trusted_evaluation_sha256
            evidence = measurement(args.evaluation_dir, pin)
            report = build_report(languages, evidence, "measured", pin)
            recheck = lambda: measurement(args.evaluation_dir, pin)
        elif args.software_fixture:
            evidence = metrics_by_language(metric_oracle.report()["metrics"])
            report = build_report(languages, evidence, "software_fixture", metric_oracle.FIXTURE_SHA256)
            recheck = lambda: None
        else:
            report = build_report(languages, {}, "none", None)
            recheck = lambda: None
        evaluate.publish(args.output_dir, report, recheck)
    except Exception:
        print("language_quality_report_rejected", file=sys.stderr)
        return 2
    print(json.dumps(report["counts"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
