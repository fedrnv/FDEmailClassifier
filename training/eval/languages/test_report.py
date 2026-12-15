"""Local coverage and publication-boundary acceptance on synthetic metadata."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import report

COMMAND = [sys.executable, "-B", str(Path(report.__file__))]


class CoverageTests(unittest.TestCase):
    def run_report(self, output, *args):
        return subprocess.run(COMMAND + ["--output-dir", str(output), *args],
                              capture_output=True, check=False)

    def test_exact_roster_and_unmeasured_report(self):
        languages = report.roster()
        self.assertEqual(len({entry["tag"] for entry in languages}), 119)
        self.assertEqual(Counter(entry["upstream_group"] for entry in languages), {
            "Indo-European": 67, "Sino-Tibetan": 4, "Afro-Asiatic": 10,
            "Austronesian": 12, "Dravidian": 4, "Turkic": 6, "Tai-Kadai": 2,
            "Uralic": 3, "Austroasiatic": 2, "Other": 9,
        })
        records = {entry["tag"]: entry["name"] for entry in languages}
        self.assertEqual([records[tag] for tag in ("zh-Hans", "zh-Hant", "yue")],
                         ["Simplified Chinese", "Traditional Chinese", "Cantonese"])
        self.assertNotIn("zh", records)
        with tempfile.TemporaryDirectory(prefix="fdec045-") as directory:
            output = Path(directory) / "empty"
            result = self.run_report(output)
            self.assertEqual(result.returncode, 0, result.stderr)
            value = json.loads((output / "metrics.json").read_bytes())
            self.assertEqual(value["counts"], dict(unsupported=119, experimental=0, verified=0))
            self.assertTrue(all(row["metrics"] is None for row in value["languages"]))
            self.assertFalse(value["public_artifact_release_approved"])

    def test_fixture_metrics_are_reproducible_without_status_promotion(self):
        with tempfile.TemporaryDirectory(prefix="fdec045-") as directory:
            outputs = [Path(directory) / name for name in ("first", "second")]
            for output in outputs:
                result = self.run_report(output, "--software-fixture")
                self.assertEqual(result.returncode, 0, result.stderr)
            first, second = [(output / "metrics.json").read_bytes() for output in outputs]
            self.assertEqual(first, second)
            value = json.loads(first)
            self.assertEqual(value["evidence_kind"], "software_fixture")
            self.assertEqual(value["counts"], dict(unsupported=119, experimental=0, verified=0))
            present = {row["tag"]: row for row in value["languages"] if row["metrics"]}
            self.assertEqual(set(present), {"en", "de"})
            self.assertEqual(present["en"]["metrics"]["topic_micro_f1"], 4 / 5)
            self.assertEqual(present["de"]["metrics"]["topic_micro_f1"], 8 / 11)
            self.assertEqual(present["en"]["reason"], "software_fixture_only")

    def test_review_is_scoped_to_exact_artifact_and_measured_language(self):
        # Exercise the projection with technical data and a mock decision.
        # Neither the fixture nor the mock enters the CLI's measured path.
        metrics = report.metrics_by_language(report.metric_oracle.report()["metrics"])
        languages = report.roster()
        pin = "a" * 64
        decisions = {(pin, "en"): "b" * 64, (pin, "fr"): "c" * 64,
                     ("d" * 64, "de"): "e" * 64}
        with patch.object(report, "REVIEWED_QUALITY_DECISIONS", decisions):
            self.assertEqual(report.build_report(languages, metrics, "software_fixture", pin)
                             ["counts"]["verified"], 0)
            rows = {row["tag"]: row for row in
                    report.build_report(languages, metrics, "measured", pin)["languages"]}
        self.assertEqual(rows["en"]["status"], "verified")
        self.assertEqual(rows["en"]["quality_decision_sha256"], "b" * 64)
        self.assertEqual(rows["de"]["status"], "experimental")
        self.assertEqual(rows["fr"]["status"], "unsupported")
        with self.assertRaisesRegex(ValueError, "language_outside_exact_roster"):
            report.build_report(languages, {"EN": metrics["en"]}, "measured", pin)

    def test_pinned_structural_evaluator_double_is_experimental_only(self):
        # This disposable envelope exercises the adapter's actual parser.
        # Its payload is technical oracle metadata and has no inference provenance.
        metrics = report.metric_oracle.report()["metrics"]
        profile = report.PROFILE.read_bytes().replace(b"\r\n", b"\n")
        model = {key: json.loads(profile)[key] for key in ("model_id", "revision")}
        model["profile_sha256"] = hashlib.sha256(profile).hexdigest()
        value = dict(schema="fdec-multilabel-report/v1",
                     scope="admitted-stock-model-held-out-evaluation",
                     actual_model_executed=True, public_artifact_release_approved=False,
                     implementation_sha256=report.evaluate.implementation_hash(),
                     prompt_sha256=report.evaluate.PROMPT_SHA256, model=model, metrics=metrics)
        for field in ("inventory_sha256", "consent_sha256", "split_receipt_sha256",
                      "annotations_sha256", "review_sha256"):
            value[field] = hashlib.sha256(("synthetic test " + field).encode()).hexdigest()
        raw = json.dumps(value).encode()
        pin = hashlib.sha256(raw).hexdigest()
        with tempfile.TemporaryDirectory(prefix="fdec045-") as directory:
            root = Path(directory)
            source, output = root / "test-double", root / "projected"
            source.mkdir()
            (source / "metrics.json").write_bytes(raw)
            (source / "receipt.json").write_text(json.dumps({
                "schema": "fdec-baseline-receipt/v1", "report_file": "metrics.json",
                "report_sha256": pin,
            }), encoding="utf-8")
            args = ("--evaluation-dir", str(source), "--trusted-evaluation-sha256", pin)
            result = self.run_report(output, *args)
            self.assertEqual(result.returncode, 0, result.stderr)
            raw_output = (output / "metrics.json").read_bytes()
            projected = json.loads(raw_output)
            self.assertEqual(projected["counts"], dict(unsupported=117, experimental=2, verified=0))
            self.assertEqual(projected["evidence_sha256"], pin)
            self.assertNotIn(str(source).encode(), raw_output)
            self.assertNotIn(value["consent_sha256"].encode(), raw_output)
            self.assertEqual(self.run_report(output, *args).returncode, 2)
            self.assertEqual((output / "metrics.json").read_bytes(), raw_output)

    def test_invalid_or_incompatible_inputs_preserve_existing_report(self):
        with tempfile.TemporaryDirectory(prefix="fdec045-") as directory:
            root = Path(directory)
            output, source, rejected = [root / name for name in ("accepted", "source", "rejected")]
            self.assertEqual(self.run_report(output).returncode, 0)
            prior = {path.name: path.read_bytes() for path in output.iterdir()}
            source.mkdir()
            evidence = source / "metrics.json"
            receipt = source / "receipt.json"

            def check_failure(args):
                for destination in (output, rejected):
                    result = self.run_report(destination, *args)
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(result.stdout, b"")
                    self.assertEqual(result.stderr.strip(), b"language_quality_report_rejected")
                self.assertEqual({path.name: path.read_bytes() for path in output.iterdir()}, prior)
                self.assertFalse(rejected.exists())

            def set_evidence(raw):
                evidence.write_bytes(raw)
                pin = hashlib.sha256(raw).hexdigest()
                receipt.write_text(json.dumps({"schema": "fdec-baseline-receipt/v1",
                                               "report_file": "metrics.json",
                                               "report_sha256": pin}), encoding="utf-8")
                return "--evaluation-dir", str(source), "--trusted-evaluation-sha256", pin

            check_failure(("--evaluation-dir", str(source)))
            check_failure(("--evaluation-dir", str(source), "--trusted-evaluation-sha256", "a" * 64))
            check_failure(set_evidence(b'{"schema":"fixture","schema":"spoof"}'))
            check_failure(set_evidence(b"not valid JSON"))
            oracle = report.metric_oracle.report()
            args = set_evidence(json.dumps(oracle).encode())
            check_failure(args)
            check_failure((*args[:-1], "0" * 64))
            receipt.write_text("{}", encoding="utf-8")
            check_failure(args)


if __name__ == "__main__":
    unittest.main()
