"""Recipe checks use isolated, counterfactual software approvals and no model."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import test_finetune as trainer_tests

ROOT = trainer_tests.ROOT
SCRIPT = ROOT / "training/datasets/open_data_recipe.py"
sys.path.insert(0, str(SCRIPT.parent))
import open_data_recipe as recipe
from source_registry import PURPOSES, REGISTRY, SCOPE


def private_args(value):
    return ["--inventory", value, "--consent", value, "--split-dir", value,
            "--annotations", value, "--prompt", value, "--source-run", value]


class PlanTests(unittest.TestCase):
    def test_production_plan_and_empty_prepare(self):
        command = [sys.executable, "-B", str(SCRIPT)]
        plan = subprocess.run(command + ["plan"], check=True, capture_output=True, text=True)
        result = json.loads(plan.stdout)
        self.assertEqual(result["status"], "insufficient_data")
        self.assertEqual(result["manifest"]["sources"], [])
        rejected = {entry["dataset_id"]: entry for entry in result["excluded"]}
        imnim = rejected["imnim/multiclass-email-classification"]
        triage = rejected["weijianzhg/email-triage-action-seed"]
        self.assertEqual(imnim["purposes"]["commercial_training"]["status"], "denied")
        self.assertNotIn("commercial_training", triage["purposes"])
        self.assertEqual(triage["purposes"]["trained_weight_distribution"]["status"], "pending")
        sentinel = "PRIVATE-NOT-A-PATH-7B69"
        prepare = subprocess.run(command + ["prepare", "--opt-in"] + private_args(sentinel),
                                 check=True, capture_output=True, text=True)
        self.assertEqual(json.loads(prepare.stdout), {
            "status": "insufficient_data", "manifest_sha256": result["manifest_sha256"],
        })
        self.assertNotIn(sentinel, prepare.stdout + prepare.stderr)


class PrepareTests(trainer_tests.TrainingAdmissionTests):
    @classmethod
    def prepare_fixture(cls, fixture):
        evidence = fixture.binding("docs/legal/datasets/report.md")
        cls.registry = {
            "schema": "fdec-audited-source-registry/v1",
            "scope": SCOPE,
            "policy": evidence,
            "sources": [
                {
                    **{name: source[name] for name in recipe.SOURCE_FIELDS},
                    "author": "Counterfactual software fixture", "license": "MIT", "evidence": [evidence],
                    "rights": {
                        purpose: {"status": "allowed", "reason": "Simulated solely for software checks"}
                        for purpose in PURPOSES
                    },
                }
                for source in fixture.sources
            ],
        }
        fixture.write(REGISTRY, cls.registry)

    def test_approved_preparation_is_reproducible_and_metadata_only(self):
        root = self.fixture.root
        before = sorted(path.relative_to(root) for path in root.rglob("*") if path.is_file())
        prepared = recipe.prepare(engine="mlx", **self.arguments)
        self.assertEqual(prepared, recipe.prepare(engine="mlx", **self.arguments))
        self.assertEqual(prepared["status"], "prepared")
        self.assertEqual(prepared["train_rows"], len(self.annotations["rows"]))
        self.assertEqual(prepared["private_input_sha256"]["annotations"], self.review["payload"]["annotations_sha256"])
        self.assertEqual(prepared["private_input_sha256"]["review"], recipe.splits.digest(self.review))
        self.assertEqual({value["dataset_id"] for value in prepared["sources"]},
                         {value["dataset_id"] for value in self.fixture.sources})
        self.assertEqual(prepared["manifest_sha256"], recipe.make_recipe(root)["manifest_sha256"])
        self.assertEqual(sorted(path.relative_to(root) for path in root.rglob("*") if path.is_file()), before)
        emitted = json.dumps(prepared)
        for token in ("technical-protocol-token", "Gate token", "software fixture", str(root)):
            self.assertNotIn(token, emitted)

    def test_open_recipe_rejects_denied_missing_and_unregistered_legacy_sources(self):
        cases = ("denied", "missing", "unregistered")
        for case in cases:
            registry = deepcopy(self.registry)
            source = registry["sources"][0]
            purpose = "fdfiles_saas_inference"
            if case == "denied":
                source["rights"][purpose]["status"] = "denied"
            elif case == "missing":
                del source["rights"][purpose]
            else:
                registry["sources"].pop(0)
            try:
                self.fixture.write(REGISTRY, registry)
                with self.subTest(case=case), patch.object(recipe, "admit") as admit:
                    plan = recipe.make_recipe(self.fixture.root)
                    self.assertEqual(len(plan["manifest"]["sources"]), 2)
                    self.assertNotIn(source["dataset_id"], {s["dataset_id"] for s in plan["manifest"]["sources"]})
                    with self.assertRaisesRegex(recipe.RecipeError, "open_data_source_not_approved"):
                        recipe.prepare(engine="mlx", **self.arguments)
                    admit.assert_not_called()
            finally:
                self.fixture.write(REGISTRY, self.registry)

    def test_sensitive_receipt_input_is_rejected_without_replay_or_echo(self):
        receipt_path = Path(self.arguments["source_runs"][0]) / "receipt.json"
        original = receipt_path.read_bytes()
        secret = "PRIVATE-DISALLOWED-FIXTURE-ONLY-578D"
        forged = json.loads(original)
        forged["input"]["dataset_id"] = secret
        forged["message_body"] = secret
        out, err = StringIO(), StringIO()
        run = recipe.prepare
        try:
            receipt_path.write_text(json.dumps(forged), encoding="utf-8")
            with patch.object(recipe, "prepare", lambda **args: run(engine=args["engine"], **self.arguments)), \
                 patch.object(recipe, "admit") as admit, redirect_stdout(out), redirect_stderr(err):
                self.assertEqual(recipe.main(["prepare", "--opt-in"] + private_args(secret)), 2)
                admit.assert_not_called()
        finally:
            receipt_path.write_bytes(original)
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(err.getvalue(), "open_data_source_receipt_not_approved\n")
        self.assertNotIn(secret, out.getvalue() + err.getvalue())
