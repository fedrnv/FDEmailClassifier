"""Plan and prepare the private D011 open-data training recipe."""
import argparse
import json
from pathlib import Path
import sys

from source_registry import make_plan, load_registry

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "training/finetune"))
from trainer_config import read as read_config
from training_inputs import admit, recheck
import split_data as splits

SOURCE_FIELDS = ("dataset_id", "revision", "artifact", "sha256")
CONFIGS = {"mlx": "mlx-trainer-v1.json", "pytorch": "peft-trainer-v1.json"}


class RecipeError(ValueError):
    """Redacted error from the recipe's source and input binding checks."""


def source_identity(value):
    return tuple(value[name] for name in SOURCE_FIELDS)


def make_recipe(policy_root=ROOT):
    registry = load_registry(policy_root)
    plan = make_plan(dict(sorted(registry.items())), None)
    profiles = {
        engine: splits.digest(read_config(ROOT / "training/config" / config))
        for engine, config in CONFIGS.items()
    }
    manifest = {
        "schema": "fdec-open-data-training-manifest/v1",
        "scope": plan["scope"],
        "required_purposes": plan["required_purposes"],
        "sources": plan["admitted"],
        "trainer_config_sha256": profiles,
    }
    return {
        "status": plan["status"],
        "manifest_sha256": splits.digest(manifest),
        "manifest": manifest,
        "excluded": plan["excluded"],
    }


def check_source_inputs(inventory, source_runs, approved_sources):
    """Check all declared source identities before ingestion can read a payload."""
    expected = {}
    for row in splits.inventory_rows(inventory):
        identity = source_identity(row["source"])
        receipt_hash = row["provenance"]["ingestion_receipt_sha256"]
        if identity not in approved_sources or expected.setdefault(receipt_hash, identity) != identity:
            raise RecipeError("open_data_source_not_approved")
    if not expected or len(source_runs) != len(expected):
        raise RecipeError("open_data_source_runs_incomplete")
    seen = set()
    for path in source_runs:
        receipt = splits.read_json(Path(path) / "receipt.json", 65536)
        receipt_hash = splits.digest(receipt)
        if receipt_hash in seen or expected.get(receipt_hash) != source_identity(receipt["input"]):
            raise RecipeError("open_data_source_receipt_not_approved")
        seen.add(receipt_hash)
    return sorted(set(expected.values()))


def prepare(*, engine, policy_root=ROOT, key=None, **inputs):
    recipe = make_recipe(policy_root)
    approved_sources = {source_identity(source) for source in recipe["manifest"]["sources"]}
    if not approved_sources:
        return {"status": "insufficient_data", "manifest_sha256": recipe["manifest_sha256"]}
    inventory = splits.read_inventory(inputs["inventory_path"])
    inventory_hash = splits.inventory_digest(inventory)
    selected = check_source_inputs(inventory, inputs["source_runs"], approved_sources)
    if key is None:
        key = splits.authority_key()
    snapshot = admit(policy_root=policy_root, key=key, **inputs)
    if (
        splits.inventory_digest(snapshot.inventory) != inventory_hash
        or check_source_inputs(snapshot.inventory, inputs["source_runs"], approved_sources) != selected
        or make_recipe(policy_root)["manifest_sha256"] != recipe["manifest_sha256"]
    ):
        raise RecipeError("open_data_inputs_changed")
    recheck(snapshot, key=key, policy_root=policy_root, now=inputs.get("now"))
    return {
        "schema": "fdec-open-data-preparation/v1",
        "status": "prepared",
        "manifest_sha256": recipe["manifest_sha256"],
        "engine": engine,
        "trainer_config_sha256": recipe["manifest"]["trainer_config_sha256"][engine],
        "sources": [dict(zip(SOURCE_FIELDS, identity)) for identity in selected],
        "private_input_sha256": {
            "inventory": inventory_hash,
            "consent": splits.digest(snapshot.consent),
            "split": splits.digest(snapshot.split["receipt"]),
            "annotations": snapshot.annotations_sha256,
            "prompt": snapshot.prompt_sha256,
            "review": snapshot.review_sha256,
        },
        "train_rows": len(snapshot.rows),
    }


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "open_data_arguments_invalid\n")


def main(argv=None):
    parser = Parser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True, parser_class=Parser)
    commands.add_parser("plan")
    build = commands.add_parser("prepare")
    build.add_argument("--opt-in", action="store_true")
    build.add_argument("--engine", choices=CONFIGS, default="mlx")
    for option in ("inventory", "consent", "split-dir", "annotations", "prompt"):
        build.add_argument("--" + option, required=True, type=Path)
    build.add_argument("--source-run", required=True, action="append", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "prepare" and not args.opt_in:
            raise RecipeError("open_data_opt_in_required")
        if args.command == "plan":
            result = make_recipe()
        else:
            result = prepare(
                engine=args.engine,
                inventory_path=args.inventory, consent_path=args.consent, split_dir=args.split_dir,
                annotations_path=args.annotations, prompt_path=args.prompt, source_runs=args.source_run,
            )
    except RecipeError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except Exception:
        print("open_data_preparation_rejected", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
