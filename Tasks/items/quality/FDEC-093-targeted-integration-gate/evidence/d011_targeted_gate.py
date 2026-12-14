"""Run D011's prepare and audit CLIs against one signed synthetic input."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "training/export/tests"))
import test_distribution_audit as audit_tests
from test_distribution_audit import audit, export_cli
import open_data_recipe as recipe
from source_registry import FALLBACK, REGISTRY, source_identity


PRIVATE_RECEIPT_TOKEN = "D011-SYNTHETIC-PRIVATE-RECEIPT-6E41"


class D011Gate(unittest.TestCase):
    def run_cli(self, command, argv):
        output, error = StringIO(), StringIO()
        before = set(self.artifact_root.rglob("*"))
        with redirect_stdout(output), redirect_stderr(error):
            status = command(argv)
        if set(self.artifact_root.rglob("*")) != before:
            self.fail("A CLI emitted unexpected filesystem artifacts")
        emitted = output.getvalue() + error.getvalue()
        for kind, token in self.private_tokens:
            representations = {token, json.dumps(token)[1:-1], token.replace("\\", "/")}
            if any(value in emitted for value in representations):
                self.fail(f"{argv[0]} emitted a private fixture {kind} token")
        return status, output.getvalue(), error.getvalue()

    def invoke(self, command, argv, expected_error=None):
        status, output, error = self.run_cli(command, argv)
        if expected_error is not None:
            self.assertEqual((status, bool(output), error), (2, False, expected_error + "\n"))
            return None
        self.assertEqual((status, error), (0, ""))
        return json.loads(output)

    def test_published_catalog_has_no_eligible_input(self):
        token = "D011-SYNTHETIC-UNKNOWN-REQUEST-FB35"
        inputs = [part for flag in ("inventory", "consent", "split-dir", "annotations", "prompt", "source-run")
                  for part in ("--" + flag, token)]
        entrypoints = (
            ("training/datasets/source_registry.py", ["--source", token, token, token, "a" * 64]),
            ("training/datasets/open_data_recipe.py", ["prepare", "--opt-in", *inputs]),
            ("training/export/export_cli.py", ["audit", "--opt-in"]),
        )
        for path, args in entrypoints:
            with self.subTest(path=path):
                result = subprocess.run([sys.executable, "-B", str(ROOT / path), *args],
                                        capture_output=True, text=True, timeout=30)
                self.assertEqual((result.returncode, result.stderr), (0, ""))
                self.assertFalse(token in result.stdout)
                self.assertEqual(json.loads(result.stdout)["status"], "insufficient_data")

    def test_one_signed_fixture_through_primary_fallback_and_audit(self):
        # Reuse the D002/D011 test fixture and inject only its isolated authority
        # at the entry points. All parsing, replay, selection and audit is real.
        fixture_type = audit_tests.DistributionAuditTests
        self.addCleanup(fixture_type.doClassCleanups)
        fixture_type.setUpClass()
        fixture = fixture_type()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.artifact_root = fixture.files.base
        args = fixture.args
        self.private_tokens = [
            ("path", str(fixture.files.base)),
            ("key", fixture.key.hex()),
            ("prompt", json.loads(args.prompt.read_bytes())["system"]),
            ("receipt", PRIVATE_RECEIPT_TOKEN),
        ]
        for snapshot in fixture.files.snapshots:
            for record in snapshot["records"]:
                self.private_tokens.extend((("subject", record["subject"]), ("body", record["body"])))
        for row in fixture.files.inventory["records"]:
            self.private_tokens.extend((("record ID", row["record_id"]),
                                        ("content hash", row["content_sha256"])))
        self.assertTrue(all(token for _, token in self.private_tokens))
        inputs = [part for field in ("inventory", "consent", "split_dir", "annotations", "prompt")
                  for part in ("--" + field.replace("_", "-"), str(getattr(args, field)))]
        for run in args.source_run:
            inputs.extend(("--source-run", str(run)))
        prepare = recipe.prepare
        audit_run = audit.run
        authority = dict(policy_root=fixture.root, key=fixture.key, now=fixture.now)
        with patch.object(recipe, "prepare", lambda **kwargs: prepare(**kwargs, **authority)), \
                patch.object(audit, "run", lambda namespace: audit_run(namespace, **authority)):
            prepare_args = ["prepare", "--opt-in", *inputs]
            audit_args = ["audit", "--opt-in", *inputs]
            primary = self.invoke(recipe.main, prepare_args)
            self.assertEqual(primary["status"], "prepared")
            self.assertEqual(primary["private_input_sha256"]["annotations"],
                             fixture.admitted.review["payload"]["annotations_sha256"])

            fallback_registry = self.fixture_fallbacks(fixture)
            optional = fallback_registry["sources"][-2:]
            requests = [part for source in optional for part in ("--source", *source_identity(source))]
            fallback = self.invoke(recipe.main, prepare_args + requests)
            self.assertEqual(fallback["status"], "prepared")
            self.assertEqual(fallback["sources"], primary["sources"])
            self.assertEqual(fallback["private_input_sha256"], primary["private_input_sha256"])
            self.assertEqual(fallback["train_rows"], primary["train_rows"])
            self.assertNotEqual(fallback["manifest_sha256"], primary["manifest_sha256"])
            self.assertEqual([row["reason"] for row in fallback["excluded"]],
                             ["required_purpose_not_allowed", "source_not_available"])

            report = self.invoke(export_cli.main, audit_args)
            self.assertEqual(report["status"], "audited")
            self.assertEqual(report["corpus"]["train_rows"], primary["train_rows"])
            self.assertEqual(sum(row["train_rows"] for row in report["sources"]), primary["train_rows"])
            self.assertEqual(
                {(r["dataset_id"], r["revision"], r["artifact_sha256"]) for r in report["sources"]},
                {(r["dataset_id"], r["revision"], r["sha256"]) for r in fallback["sources"]},
            )
            for purpose in ("commercial_inference", "public_weight_distribution"):
                self.assertEqual(report["model_card"][purpose]["status"], "blocked")
            self.assertEqual(report["model_card"]["quality"]["real_email"], "unverified")
            self.assertFalse(report["model_card"]["published"])

            for case, error in (
                ("unknown", "audit_inventory_source_unregistered"),
                ("missing", "audit_inventory_source_training_rights_not_allowed"),
                ("denied", "audit_inventory_source_training_rights_not_allowed"),
                ("changed", "audit_inventory_source_identity_changed"),
            ):
                with self.subTest(case=case):
                    registry = deepcopy(fixture.registry)
                    source = registry["sources"][0]
                    if case == "unknown":
                        registry["sources"].pop(0)
                    elif case == "missing":
                        del source["rights"]["commercial_training"]
                    elif case == "denied":
                        source["rights"]["commercial_training"]["status"] = "denied"
                    else:
                        source["sha256"] = "b" * 64
                    fixture.files.write(REGISTRY, registry)
                    self.invoke(recipe.main, prepare_args, "open_data_source_not_approved")
                    self.invoke(export_cli.main, audit_args, error)
            fixture.files.write(REGISTRY, fixture.registry)
            receipt = args.source_run[0] / "receipt.json"
            original = receipt.read_bytes()
            forged = json.loads(original)
            forged["message_body"] = PRIVATE_RECEIPT_TOKEN
            try:
                receipt.write_text(json.dumps(forged), encoding="utf-8")
                self.invoke(recipe.main, prepare_args, "open_data_source_receipt_not_approved")
                self.invoke(export_cli.main, audit_args, "audit_source_receipts_incomplete_or_changed")
            finally:
                receipt.write_bytes(original)

    @staticmethod
    def fixture_fallbacks(fixture):
        registry = deepcopy(fixture.registry)
        for index, source in enumerate(registry["sources"]):
            path = f"training/config/d011-fallback-{index}.json"
            fixture.files.write(path, {
                "schema": "fdec-project-fallback-review/v1",
                "identity": dict(zip(recipe.SOURCE_FIELDS, source_identity(source))),
                "authorship": "independently-reviewed-project-human-authored",
            })
            source[FALLBACK] = fixture.files.binding(path)
        denied, absent = (deepcopy(fixture.registry["sources"][0]) for _ in range(2))
        denied["dataset_id"] = "fixture/denied-optional"
        denied["rights"]["commercial_training"] = {
            "status": "denied", "reason": "Synthetic optional-source rights deliberately withheld",
        }
        absent["dataset_id"] = "fixture/absent-optional"
        registry["sources"].extend((denied, absent))
        fixture.files.write(REGISTRY, registry)
        return registry


if __name__ == "__main__":
    unittest.main(verbosity=2, failfast=True)
