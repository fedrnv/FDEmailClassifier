"""Exercise the D011 CLI with isolated, metadata-only registries."""

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
CLI = Path("training/datasets/source_registry.py")
REGISTRY = Path("training/config/audited-source-registry-v1.json")
PURPOSES = ("commercial_training", "fdfiles_saas_inference", "trained_weight_distribution")
SENTINEL = "PRIVATE-CONTENT-SENTINEL"


class SourceRegistryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        cli = self.root / CLI
        cli.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / CLI, cli)
        self.evidence = self.root / "docs/legal/fixture.md"
        self.evidence.parent.mkdir(parents=True)
        self.evidence.write_bytes(b"Invented metadata-only technical fixture.\n")
        self.registry = self.root / REGISTRY
        self.registry.parent.mkdir(parents=True)
        self.binding = {
            "path": self.evidence.relative_to(self.root).as_posix(),
            "sha256": hashlib.sha256(self.evidence.read_bytes()).hexdigest(),
        }

    def source(self, name):
        return {
            "dataset_id": f"fixture/{name}",
            "revision": "1" * 40,
            "artifact": f"unused/{name}.fixture",
            "sha256": "2" * 64,
            "author": "Local test",
            "license": "Test-only",
            "evidence": [self.binding],
            "rights": {
                purpose: {"status": "allowed", "reason": "Simulated decision for technical fixture."}
                for purpose in PURPOSES
            },
        }

    def write_registry(self, *sources):
        self.registry.write_text(json.dumps({
            "schema": "fdec-audited-source-registry/v1",
            "scope": "specialized-email-classifier",
            "policy": self.binding,
            "sources": sources,
        }), encoding="utf-8")

    def invoke(self, *args, root=None):
        root = root or self.root
        return subprocess.run(
            [sys.executable, "-B", str(root / CLI), *args],
            cwd=root, text=True, capture_output=True, timeout=15, check=False,
        )

    def assert_plan(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        plan = json.loads(result.stdout)
        self.assertEqual(plan["required_purposes"], list(PURPOSES))
        return plan

    def request(self, source, **changes):
        request = {**source, **changes}
        return ["--source", *(request[key] for key in ("dataset_id", "revision", "artifact", "sha256"))]

    def test_denied_and_missing_sources_do_not_block_admitted_fixture(self):
        permitted = self.source("permitted")
        denied = self.source("denied")
        denied["rights"]["commercial_training"]["status"] = "denied"
        missing = self.source("missing")
        del missing["rights"]["fdfiles_saas_inference"]
        pending = self.source("pending")
        pending["rights"]["trained_weight_distribution"]["status"] = "pending"
        self.write_registry(permitted, denied, missing, pending)
        result = self.invoke()
        plan = self.assert_plan(result)
        self.assertEqual(plan["status"], "ready")
        self.assertEqual(plan["admitted"], [permitted])
        self.assertEqual(
            [item["purposes"] for item in plan["excluded"]],
            [
                {"commercial_training": denied["rights"]["commercial_training"]},
                {"fdfiles_saas_inference": {"status": "missing", "reason": "no reviewed decision"}},
                {"trained_weight_distribution": pending["rights"]["trained_weight_distribution"]},
            ],
        )
        for source in (denied, missing, pending):
            self.assertNotIn(source["artifact"], result.stdout + result.stderr)
        self.assertFalse((self.root / "unused").exists())

    def test_unknown_and_mismatched_metadata_is_excluded_without_echo(self):
        permitted = self.source("permitted")
        self.write_registry(permitted)
        result = self.invoke(
            *self.request(permitted, dataset_id=f"fixture/{SENTINEL}"),
            *self.request(permitted, artifact=SENTINEL),
            *self.request(permitted, revision="3" * 40),
            *self.request(permitted, sha256="4" * 64),
            *self.request(permitted),
            *self.request(permitted),
        )
        plan = self.assert_plan(result)
        self.assertNotIn(SENTINEL, result.stdout + result.stderr)
        self.assertEqual(plan["admitted"], [permitted])
        self.assertEqual(
            [item["reason"] for item in plan["excluded"]],
            ["source_not_registered", "source_identity_mismatch", "source_identity_mismatch",
             "source_identity_mismatch", "source_already_admitted"],
        )

    def test_malformed_selection_does_not_echo_supplied_content(self):
        result = self.invoke(SENTINEL)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("Source selection rejected", result.stderr)
        self.assertNotIn(SENTINEL, result.stderr)

    def test_stock_catalog_is_insufficient_for_all_three_purposes(self):
        plan = self.assert_plan(self.invoke(root=ROOT))
        self.assertEqual(plan["status"], "insufficient_data")
        self.assertEqual(plan["admitted"], [])
        self.assertEqual(len(plan["excluded"]), 5)
        seed = next(entry for entry in plan["excluded"]
                    if entry["dataset_id"] == "weijianzhg/email-triage-action-seed")
        self.assertEqual(set(seed["purposes"]), {"fdfiles_saas_inference", "trained_weight_distribution"})

    def test_tampered_evidence_rejects_entire_registry(self):
        self.write_registry(self.source("permitted"))
        self.evidence.write_text(SENTINEL, encoding="utf-8")
        result = self.invoke()
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("changed or empty evidence", result.stderr)
        self.assertNotIn(SENTINEL, result.stderr)

    def test_fully_allowed_row_without_exact_artifact_hash_is_excluded(self):
        permitted = self.source("permitted")
        permitted["sha256"] = None
        self.write_registry(permitted)
        plan = self.assert_plan(self.invoke())
        self.assertEqual(plan["status"], "insufficient_data")
        self.assertEqual(plan["admitted"], [])
        self.assertEqual(plan["excluded"][0]["reason"], "artifact_identity_incomplete")
