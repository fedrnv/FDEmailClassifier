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
from source_registry import FALLBACK, PURPOSES, REGISTRY, SCOPE, RegistryError, source_identity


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
        spam = rejected["talby/spamassassin"]
        self.assertEqual(spam["purposes"]["commercial_training"]["status"], "denied")
        self.assertEqual({source["source_family"] for source in result["unresolved_optional_sources"]},
                         {"Enron", "Unaudited external LLM output"})
        self.assertEqual(json.loads(prepare.stdout), {
            name: result[name] for name in ("status", "manifest_sha256", "excluded", "unresolved_optional_sources")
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

    def mark_fallback(self, source, *, valid=True):
        identity = {name: source[name] for name in recipe.SOURCE_FIELDS}
        if not valid:
            identity["sha256"] = "0" * 64
        path = f"training/config/fallback-review-{source['dataset_id'].split('/')[-1]}.json"
        self.fixture.write(path, {
            "schema": "fdec-project-fallback-review/v1",
            "identity": identity,
            "authorship": "independently-reviewed-project-human-authored",
        })
        self.addCleanup((self.fixture.root / path).unlink)
        source[FALLBACK] = self.fixture.binding(path)

    def use_registry(self, registry):
        self.fixture.write(REGISTRY, registry)
        self.addCleanup(self.fixture.write, REGISTRY, self.registry)

    def test_fallback_prepares_through_cli_when_optional_primary_is_denied(self):
        registry = deepcopy(self.registry)
        for source in registry["sources"]:
            self.mark_fallback(source)
        denied = deepcopy(self.registry["sources"][0])
        denied["dataset_id"] = "fixture/denied-optional"
        denied["rights"]["commercial_training"] = {"status": "denied", "reason": "Fixture rights deliberately withheld"}
        registry["sources"].append(denied)
        # This source is rights-eligible in metadata, but absent from the signed input.
        absent = deepcopy(self.registry["sources"][0])
        absent["dataset_id"] = "fixture/absent-primary"
        registry["sources"].append(absent)
        self.use_registry(registry)
        self.assertEqual(recipe.make_recipe(self.fixture.root)["manifest"]["sources"], [absent])
        real_prepare = recipe.prepare
        out, err = StringIO(), StringIO()
        argv = ["prepare", "--opt-in", "--source", *source_identity(denied), "--source", *source_identity(absent)]
        for flag, name in (("inventory", "inventory_path"), ("consent", "consent_path"),
                           ("split-dir", "split_dir"), ("annotations", "annotations_path"), ("prompt", "prompt_path")):
            argv.extend(["--" + flag, str(self.arguments[name])])
        for directory in self.arguments["source_runs"]:
            argv.extend(["--source-run", str(directory)])
        with patch.object(recipe, "prepare", lambda **args: real_prepare(
            **args, policy_root=self.fixture.root, key=self.fixture.key, now=self.fixture.now
        )), redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(recipe.main(argv), 0)
        self.assertEqual(err.getvalue(), "")
        result = json.loads(out.getvalue())
        self.assertEqual(result["status"], "prepared")
        self.assertEqual(len(result["sources"]), len(self.fixture.sources))
        self.assertEqual([entry["reason"] for entry in result["excluded"]],
                         ["required_purpose_not_allowed", "source_not_available"])
        self.assertNotIn(str(self.fixture.root), out.getvalue())

    def test_eligible_primary_suppresses_fallback(self):
        registry = deepcopy(self.registry)
        self.mark_fallback(registry["sources"][0])
        self.use_registry(registry)
        plan = recipe.make_recipe(self.fixture.root)
        self.assertEqual(plan["manifest"]["sources"], sorted(registry["sources"][1:], key=lambda s: s["dataset_id"]))
        self.assertEqual(plan["excluded"][0]["reason"], "eligible_primary_available")
        requested = [source_identity(registry["sources"][1]), ("PRIVATE-ID", "PRIVATE", "PRIVATE", "PRIVATE")]
        plan = recipe.make_recipe(self.fixture.root, requested=requested)
        self.assertEqual(plan["manifest"]["sources"], [registry["sources"][1]])
        self.assertNotIn("PRIVATE", json.dumps(plan))

    def test_all_denied_skips_inventory_and_payload(self):
        registry = deepcopy(self.registry)
        self.mark_fallback(registry["sources"][0])
        for source in registry["sources"]:
            del source["rights"]["commercial_training"]
        self.use_registry(registry)
        with patch.object(recipe.splits, "read_inventory", side_effect=AssertionError), patch.object(recipe, "admit") as admit:
            result = recipe.prepare(engine="mlx", **self.arguments)
        self.assertEqual(result["status"], "insufficient_data")
        self.assertEqual(len(result["excluded"]), len(self.fixture.sources))
        admit.assert_not_called()

    def test_fallback_review_must_bind_exact_artifact(self):
        registry = deepcopy(self.registry)
        self.mark_fallback(registry["sources"][0], valid=False)
        self.use_registry(registry)
        with self.assertRaisesRegex(RegistryError, "review does not match"):
            recipe.make_recipe(self.fixture.root)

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
