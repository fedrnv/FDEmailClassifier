"""Signed synthetic training provenance and counterfactual rights only."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
for directory in ("training/export", "training/finetune/tests"):
    sys.path.insert(0, str(ROOT / directory))
import distribution_audit as audit
import export_cli
import local_model
from common import digest_file, verify_candidate
from source_registry import PURPOSES, REGISTRY
import split_data as splits
import test_export
import test_finetune as trainer_tests


class DistributionAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        class Fixture(trainer_tests.TrainingAdmissionTests):
            @classmethod
            def prepare_fixture(cls, fixture):
                evidence = fixture.binding("docs/legal/datasets/report.md")
                cls.registry = dict(schema="fdec-audited-source-registry/v1", scope=audit.SCOPE,
                                    policy=evidence, sources=[
                    dict(**{name: source[name] for name in ("dataset_id", "revision", "artifact", "sha256")},
                         author="Counterfactual software fixture", license="MIT", evidence=[evidence],
                         rights={purpose: dict(status="allowed", reason="Counterfactual software fixture")
                                 for purpose in PURPOSES})
                    for source in fixture.sources
                ])
                fixture.write(REGISTRY, cls.registry)
        cls.admitted = Fixture
        cls.addClassCleanup(Fixture.doClassCleanups)
        Fixture.setUpClass()

    def setUp(self):
        fixture = self.admitted.fixture
        self.root, self.key, self.now = fixture.root, fixture.key, fixture.now
        self.files = fixture
        source = self.admitted.arguments
        self.args = SimpleNamespace(opt_in=True, inventory=source["inventory_path"], consent=source["consent_path"],
                                    split_dir=source["split_dir"], annotations=source["annotations_path"],
                                    prompt=source["prompt_path"], source_run=list(source["source_runs"]),
                                    checkpoint=None, model_dir=None, candidate_dir=None)
        self.files.write(REGISTRY, self.admitted.registry)
        self.model_policy = dict(schema="fdec-distribution-audit-policy/v1", scope=audit.SCOPE,
                                 commercial_inference=[], quality=[])
        self.files.write(audit.POLICY, self.model_policy)
        self.registry = deepcopy(self.admitted.registry)

    def audit(self):
        return audit.run(self.args, policy_root=self.root, key=self.key, now=self.now)

    def make_checkpoint(self, engine="pytorch"):
        directory = self.root / "training/data/audit-model"
        directory.mkdir(exist_ok=True)
        weights = directory / "model.safetensors"
        weights.write_bytes(b"synthetic stand-in, never decoded")
        model_digest = digest_file(weights)
        profile = dict(model_id="fixture/model", revision="a"*40, files=[
            dict(path=weights.name, algorithm="sha256", digest=model_digest["sha256"], size=model_digest["size"])
        ])
        profile_file = self.root / "training/data/audit-profile.json"
        self.files.write(profile_file.relative_to(self.root), profile)
        profile_patch = patch.object(local_model, "PROFILE", profile_file)
        profile_patch.start()
        self.addCleanup(profile_patch.stop)
        snapshot = audit.training_inputs.admit(**self.admitted.arguments)
        config = trainer_tests.config.read(ROOT / "training/config/peft-trainer-v1.json")
        identity = dict(model_id=profile["model_id"], revision=profile["revision"], targets=trainer_tests.config.TARGET_MODULES,
                        backend=config["backend"], engine=engine)
        context = trainer_tests.train.run_context(config, SimpleNamespace(identity=identity), snapshot, engine)
        self.args.model_dir = directory
        self.args.checkpoint = self.files.base / ("audit-checkpoint-" + self._testMethodName)
        trainer_tests.checkpoints.save(self.args.checkpoint, state=None, context=context, step=1, key=self.key,
                                       writer=lambda _, path: path.write_bytes(b"software fixture state"),
                                       current_check=lambda: None, policy_root=self.root)
        return profile, audit.provenance(snapshot)

    def review(self, kind, subject, **fields):
        path = f"models/audits/audit-{kind}.json"
        text = f"models/audits/audit-{kind}.md"
        audit_dir = self.root / "models/audits"
        audit_dir.mkdir(parents=True, exist_ok=True)
        (self.root / text).write_bytes(b"Counterfactual independent software fixture review.\n")
        evidence = lambda relative: dict(path=relative, sha256=digest_file(self.root / relative)["sha256"])
        self.files.write(path, dict(schema="fdec-distribution-audit-review/v1", kind=kind, status="accepted",
                                   subject=subject, reviewer="independent fixture reviewer", reviewed_at="2025-01-01T00:00:00Z",
                                   evidence=[evidence(text)], **fields))
        self.model_policy[kind] = [dict(subject=subject, review=evidence(path))]
        self.files.write(audit.POLICY, self.model_policy)

    def candidate(self, profile, provenance, checkpoint):
        context = dict(kind="fdec-trained-export/v1", variants=list(audit.release_gate.VARIANTS),
                       model_runtime_load_verified=True, base_model_sha256=profile["files"][0]["digest"],
                       training_provenance=provenance, checkpoint_metadata_sha256=checkpoint)
        fixture = test_export.ExportTests("test_separate_documented_rights_gate_and_current_authority")
        fixture.setUp()
        fixture.key = self.key
        self.addCleanup(fixture.doCleanups)
        directory, _, _, _ = fixture.make_counterfactual_release(context=context, policy_root=self.root)
        self.args.candidate_dir = directory
        return splits.read_json(directory / "receipt.json")["manifest_sha256"]

    def test_cli_insufficient_data_and_static_failure(self):
        command = [sys.executable, "-B", str(ROOT / "training/export/export_cli.py"), "audit", "--opt-in"]
        emitted = subprocess.run(command, capture_output=True, text=True, check=True)
        value = json.loads(emitted.stdout)
        self.assertEqual(value["status"], "insufficient_data")
        self.assertIsNone(value["corpus"])
        for purpose in ("commercial_inference", "public_weight_distribution"):
            self.assertEqual(value["model_card"][purpose]["status"], "blocked")
        private = "PRIVATE-NOT-AN-INPUT-PATH"
        rejected = subprocess.run(command + ["--inventory", private], capture_output=True, text=True)
        self.assertEqual(rejected.returncode, 2)
        self.assertEqual((rejected.stdout, rejected.stderr), ("", "audit_inputs_incomplete\n"))

    def test_cli_deterministic_train_only_aggregate_and_privacy(self):
        real_run = audit.run
        argv = ["audit", "--opt-in"]
        for flag, attr in (("inventory", "inventory"), ("consent", "consent"), ("split-dir", "split_dir"),
                           ("annotations", "annotations"), ("prompt", "prompt")):
            argv.extend(["--" + flag, str(getattr(self.args, attr))])
        for directory in self.args.source_run:
            argv.extend(["--source-run", str(directory)])
        out, err = StringIO(), StringIO()
        with patch.object(audit, "run", lambda args: real_run(args, policy_root=self.root, key=self.key, now=self.now)):
            with redirect_stdout(out), redirect_stderr(err):
                self.assertEqual(export_cli.main(argv), 0)
        self.assertEqual(err.getvalue(), "")
        result = json.loads(out.getvalue())
        self.args.source_run.reverse()
        self.assertEqual(result, json.loads(splits.canonical_json(self.audit())))
        self.assertEqual(result["corpus"]["train_rows"], len(self.admitted.annotations["rows"]))
        self.assertGreater(result["corpus"]["dedup_lineage"]["train_components"], 0)
        self.assertEqual(sum(row["train_rows"] for row in result["sources"]), result["corpus"]["train_rows"])
        self.assertTrue(all(row["source_audit_sha256"] and row["evidence_sha256"] for row in result["sources"]))
        for row in self.files.inventory["records"]:
            self.assertNotIn(row["record_id"], out.getvalue())
            self.assertNotIn(row["content_sha256"], out.getvalue())
        for sentinel in (str(self.root), "technical-protocol-token", "Gate token", "software fixture"):
            self.assertNotIn(sentinel, out.getvalue())

    def test_unregistered_denied_and_changed_inputs_reject_before_payload(self):
        for state in ("unknown", "missing", "denied", "changed"):
            current = deepcopy(self.registry)
            source = current["sources"][0]
            if state == "unknown":
                current["sources"].pop(0)
            elif state == "missing":
                del source["rights"]["commercial_training"]
            elif state == "denied":
                source["rights"]["commercial_training"]["status"] = "denied"
            else:
                source["sha256"] = "b" * 64
            self.files.write(REGISTRY, current)
            with self.subTest(state=state), patch.object(audit.training_inputs, "admit") as admit:
                with self.assertRaises(ValueError):
                    self.audit()
                admit.assert_not_called()
        self.files.write(REGISTRY, self.registry)
        annotation = self.args.annotations
        try:
            annotation.write_bytes(self.admitted.annotation_bytes + b"\n")
            with self.assertRaises(ValueError):
                self.audit()
        finally:
            annotation.write_bytes(self.admitted.annotation_bytes)

    def test_authenticated_checkpoint_and_separate_purpose_decisions(self):
        profile, provenance = self.make_checkpoint()
        checkpoint = digest_file(self.args.checkpoint / "metadata.json")["sha256"]
        manifest = self.candidate(profile, provenance, checkpoint)
        verify_candidate(self.args.candidate_dir, key=self.key)
        initial = self.audit()
        card = initial["model_card"]
        self.assertEqual(card["checkpoint"]["metadata_sha256"], checkpoint)
        self.assertEqual(card["commercial_inference"]["reason"], "commercial_inference_review_not_cleared")
        self.assertEqual(card["public_weight_distribution"]["reason"], "independent_quality_review_not_cleared")
        self.review("quality", dict(candidate_manifest_sha256=manifest, checkpoint_metadata_sha256=checkpoint),
                    cohorts=["synthetic"])
        card = self.audit()["model_card"]
        self.assertEqual(card["commercial_inference"]["status"], "blocked")
        self.assertEqual(card["public_weight_distribution"]["status"], "eligible_for_operator_review")
        self.assertEqual(card["quality"]["real_email"], "unverified")
        self.assertFalse(card["published"])

        subject = dict(checkpoint_metadata_sha256=checkpoint, base_model_sha256=profile["files"][0]["digest"])
        self.review("commercial_inference", subject)
        used = next(item for item in initial["sources"] if item["train_rows"])
        matched = next(item for item in self.registry["sources"] if item["dataset_id"] == used["dataset_id"])
        matched["rights"]["trained_weight_distribution"]["status"] = "denied"
        self.files.write(REGISTRY, self.registry)
        card = self.audit()["model_card"]
        self.assertEqual(card["commercial_inference"]["status"], "reviewed_eligible")
        self.assertEqual(card["public_weight_distribution"]["sources"], {used["dataset_id"]: "denied"})
        (self.root / "models/audits/audit-commercial_inference.md").write_bytes(b"Changed evidence")
        self.assertIsNone(audit.reviewed_model(self.root, "commercial_inference", subject, self.now))

        snapshot = audit.training_inputs.admit(**self.admitted.arguments)
        (self.args.checkpoint / "state.pt").write_bytes(b"Changed checkpoint")
        with self.assertRaises(ValueError):
            audit.verify_checkpoint(self.args, snapshot, self.key, policy_root=self.root, now=self.now)


if __name__ == "__main__":
    unittest.main()
