"""Authenticate a real FDEC trainer checkpoint against current independently reviewed data."""
import hashlib
from pathlib import Path
from common import ROOT, ExportError
import split_data as splits
import training_inputs
import trainer_config
import train
import checkpoints
from local_model import verify_snapshot
from torch_engine import TARGET_MODULES


def inputs(args, key):
    return dict(inventory_path=args.inventory, consent_path=args.consent, split_dir=args.split_dir, annotations_path=args.annotations, prompt_path=args.prompt, source_runs=args.source_run, key=key)


def provenance(snapshot):
    return dict(inventory_sha256=splits.inventory_digest(snapshot.inventory), consent_sha256=splits.digest(snapshot.consent), split_receipt_sha256=splits.digest(snapshot.split["receipt"]),
                annotations_sha256=snapshot.annotations_sha256, prompt_sha256=snapshot.prompt_sha256, review_sha256=snapshot.review_sha256)


def checkpoint_context(args, key):
    try:
        snapshot = training_inputs.admit(**inputs(args, key))
        context, profile, _, _ = verify_checkpoint(args, snapshot, key)
        return snapshot, context, profile
    except Exception:
        raise ExportError("trained_checkpoint_lineage_rejected") from None


def verify_checkpoint(args, snapshot, key, *, policy_root=ROOT, now=None, allow_mlx=False):
    """Authenticate checkpoint state without decoding tensors."""
    directory = Path(args.checkpoint)
    receipt = splits.read_json(directory / "receipt.json", 1_000_000)
    context = receipt["payload"]["context"]
    allowed = {"fdec-peft-run-context/v1"}
    if allow_mlx:
        allowed.add("fdec-mlx-run-context/v1")
    expected = provenance(snapshot)
    fields = {"schema", "config", "model", "implementation_sha256", *expected}
    if (set(context) != fields or context["schema"] not in allowed
            or context["implementation_sha256"] != train.implementation_hash()
            or any(context[name] != value for name, value in expected.items())):
        raise ExportError("checkpoint_context_changed")
    trainer_config.validate(context["config"])
    profile = verify_snapshot(args.model_dir)
    model = context["model"]
    if (model["model_id"] != profile["model_id"] or model["revision"] != profile["revision"]
            or model["targets"] != TARGET_MODULES or model["backend"] != context["config"]["backend"]):
        raise ExportError("checkpoint_model_changed")
    if context["schema"] == "fdec-mlx-run-context/v1" and (model.get("engine") != "mlx" or model["backend"] != "lora"):
        raise ExportError("checkpoint_model_changed")
    metadata = splits.read_bytes(directory / "metadata.json", 1_000_000)
    if splits.strict_json(metadata.decode("utf-8-sig")) != receipt["payload"]:
        raise ExportError("checkpoint_metadata_changed")

    def current_check():
        training_inputs.recheck(snapshot, key=key, policy_root=policy_root, now=now)
        if (splits.read_json(directory / "receipt.json", 1_000_000) != receipt
                or splits.read_bytes(directory / "metadata.json", 1_000_000) != metadata):
            raise ExportError("checkpoint_metadata_changed")

    step, _ = checkpoints.load(directory, context=context, key=key, reader=lambda data: None, current_check=current_check)
    return context, profile, hashlib.sha256(metadata).hexdigest(), step
