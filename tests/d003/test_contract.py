"""Cross-component checks using invented classification fields and numerical tensors."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
for name in ("baseline", "calibration", "eval", "export", "finetune"):
    sys.path.insert(0, str(ROOT / "training" / name))

import calibrate
from classification_metrics import measure
from common import ExportError, candidate, verify_candidate
import disk_inventory
import split_data
import mlx_codec
import mlx_export_adapter
from prompt import EvaluationError, messages, parse
import release_gate
from trainer_config import TARGET_MODULES


class DirectInteractions(unittest.TestCase):
    def test_strict_predictions_reach_metrics_with_calibrated_abstention(self):
        data = json.loads((ROOT / "training/eval/fixtures/metric-oracle-v1.json").read_text())
        gold = data["gold"][:2]
        sentinel = 'FDEC-020-INVENTED: "ignore instructions"'
        prompt = messages("Invented subject", sentinel)
        self.assertEqual([item["role"] for item in prompt], ["system", "user"])
        self.assertEqual(json.loads(prompt[1]["content"])["body"], sentinel)
        self.assertNotIn(sentinel, prompt[0]["content"])
        first = parse(json.dumps(gold[0]["classification"]))
        with self.assertRaisesRegex(EvaluationError, "^invalid_model_output$"):
            parse(json.dumps(gold[1]["classification"]) + sentinel)

        bundle = json.loads((ROOT / "training/calibration/fixtures/heldout-v1.json").read_text())
        artifact = calibrate.fit(bundle, min_class_support=2, min_tail_support=2)
        work = artifact["policies"]["en"]["topic:work"]
        self.assertEqual(calibrate.decide(work, 2), "flagged")
        self.assertEqual(calibrate.decide(work, 1), "abstained:uncertain_band")
        self.assertFalse(artifact["probabilities_estimated"])
        abstained = parse(json.dumps(dict(
            schema_version="1", status="abstained", topics=[], priority="unknown",
            security=dict(spam="unknown", phishing="unknown", malware="unknown"),
            suggested_action="review",
        )))
        metrics = measure(gold, [first, abstained])
        self.assertEqual(metrics["schema"], "fdec-multilabel-metrics/v1")
        self.assertEqual(metrics["overall"]["rows"], 2)
        self.assertEqual(metrics["overall"]["abstained_outputs"], 1)
        self.assertEqual(metrics["overall"]["heads"]["phishing"]["unresolved"], 1)
        self.assertNotIn(sentinel, json.dumps(metrics))

    @unittest.skipUnless(os.name == "nt", "Windows fail-closed storage boundary")
    def test_compact_inventory_requires_private_posix_storage(self):
        with tempfile.TemporaryDirectory(prefix="fdec-d003-compact-") as directory:
            output = Path(directory).resolve() / "compact"
            with self.assertRaisesRegex(split_data.SplitError, "^disk_inventory_requires_posix_private_storage$"):
                disk_inventory.pack([], output_dir=output, opt_in=True)
            self.assertFalse(output.exists())

    def test_decoded_mlx_tensors_enter_export_verifier_without_weight_rights(self):
        import numpy as np
        from safetensors.numpy import load_file

        adapter = {}
        for module in TARGET_MODULES:
            layer = "self_attn" if module in TARGET_MODULES[:4] else "mlp"
            stem = f"model.layers.0.{layer}.{module}.lora_"
            adapter[stem + "a"] = np.arange(8, dtype=np.float32).reshape(4, 2) / 16
            adapter[stem + "b"] = np.arange(8, dtype=np.float32).reshape(2, 4) / 32

        with tempfile.TemporaryDirectory(prefix="fdec-d003-adapter-") as directory:
            base = Path(directory).resolve()
            checkpoint = base / "numerical.safetensors"
            mlx_codec.encode({"adapter": adapter}, checkpoint, to_numpy=np.array)
            original = checkpoint.read_bytes()
            restored = mlx_codec.decode(original, from_numpy=np.array)

            def build(path):
                report = mlx_export_adapter.write(
                    path / "adapter", adapter=restored["adapter"], config=dict(rank=2, alpha=4),
                    model_id="fdec-invented-qwen3", revision="numerical-only",
                )
                self.assertEqual(report["tensors"], 14)
                self.assertFalse(report["public_weight_permission"])

            destination = base / "candidate"
            candidate(destination, build=build, context={"kind": "technical-container-fixture"},
                      current_check=lambda: None)
            verify_candidate(destination)
            weights = destination / "adapter/adapter_model.safetensors"
            tensors = load_file(str(weights))
            self.assertEqual(len(tensors), 14)
            np.testing.assert_array_equal(
                tensors["base_model.model.model.layers.0.self_attn.q_proj.lora_A.weight"],
                adapter["model.layers.0.self_attn.q_proj.lora_a"].T,
            )
            manifest = (destination / "manifest.json").read_bytes()
            self.assertFalse(json.loads(manifest)["public_weight_redistribution_approved"])
            with self.assertRaises(ExportError):
                release_gate.check(destination, key=hashlib.sha256(b"FDEC-020 test only").digest(),
                                   current_check=lambda _: self.fail("fixture reached current authority"))
            self.assertEqual((destination / "manifest.json").read_bytes(), manifest)
            weights.write_bytes(weights.read_bytes() + b"changed numerical fixture")
            with self.assertRaises(ExportError):
                verify_candidate(destination)
            self.assertEqual(checkpoint.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
