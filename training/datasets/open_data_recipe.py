"""Plan and prepare the private D011 open-data training recipe."""
import argparse
import json
from pathlib import Path
import sys

from source_registry import SOURCE_FIELDS, load_registry, make_plan, source_identity

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "training/finetune"))
from trainer_config import read as read_config
from training_inputs import admit, recheck
import split_data as splits

CONFIGS = {"mlx": "mlx-trainer-v1.json", "pytorch": "peft-trainer-v1.json"}
UNRESOLVED_OPTIONAL = (
    {"source_family": "Enron", "reason": "Unresolved Enron editions lack an exact message-rights and privacy clearance."},
    {"source_family": "Unaudited external LLM output", "reason": "Exact output provenance and applicable generation and reuse rights require review."},
)


class RecipeError(ValueError):
    """Redacted error from the recipe's source and input binding checks."""


def make_recipe(policy_root=ROOT, *, requested=None, available=None):
    registry = dict(sorted(load_registry(policy_root).items()))
    plan = make_plan(registry, requested, available=available)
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
        "unresolved_optional_sources": UNRESOLVED_OPTIONAL,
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


def prepare(*, engine, policy_root=ROOT, key=None, requested=None, **inputs):
    if requested is not None:
        requested = tuple(requested)
    recipe = make_recipe(policy_root, requested=requested)
    if recipe["status"] == "ready":
        inventory = splits.read_inventory(inputs["inventory_path"])
        available = {source_identity(row["source"]) for row in splits.inventory_rows(inventory)}
        recipe = make_recipe(policy_root, requested=requested, available=available)
    report = {name: recipe[name] for name in ("manifest_sha256", "excluded", "unresolved_optional_sources")}
    if recipe["status"] == "insufficient_data":
        return {"status": "insufficient_data", **report}
    approved_sources = {source_identity(source) for source in recipe["manifest"]["sources"]}
    inventory_hash = splits.inventory_digest(inventory)
    selected = check_source_inputs(inventory, inputs["source_runs"], approved_sources)
    if key is None:
        key = splits.authority_key()
    snapshot = admit(policy_root=policy_root, key=key, **inputs)
    if (
        splits.inventory_digest(snapshot.inventory) != inventory_hash
        or check_source_inputs(snapshot.inventory, inputs["source_runs"], approved_sources) != selected
        or make_recipe(policy_root, requested=requested, available=available) != recipe
    ):
        raise RecipeError("open_data_inputs_changed")
    recheck(snapshot, key=key, policy_root=policy_root, now=inputs.get("now"))
    return {
        "schema": "fdec-open-data-preparation/v1",
        "status": "prepared",
        **report,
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
    plan = commands.add_parser("plan")
    build = commands.add_parser("prepare")
    for command in (plan, build):
        command.add_argument(
            "--source", action="append", nargs=4, metavar=("ID", "REVISION", "ARTIFACT", "SHA256"),
            help="Consider this exact optional source. Repeat to select primary candidates.",
        )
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
            result = make_recipe(requested=args.source)
        else:
            result = prepare(
                engine=args.engine, requested=args.source,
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
