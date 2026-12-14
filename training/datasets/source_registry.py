"""Plan D011 dataset admission from the versioned, reviewed metadata registry."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


REGISTRY = Path("training/config/audited-source-registry-v1.json")
PURPOSES = ("commercial_training", "fdfiles_saas_inference", "trained_weight_distribution")
SCOPE = "specialized-email-classifier"
SOURCE_FIELDS = ("dataset_id", "revision", "artifact", "sha256")
FALLBACK = "project_authored_fallback"
EVIDENCE_DIRS = ("docs/legal/", "training/config/", "training/augmentation/")


class RegistryError(ValueError):
    """The reviewed catalog cannot safely be used."""


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise RegistryError("duplicate registry field")
        result[key] = value
    return result


def fields(value, names):
    if not isinstance(value, dict) or value.keys() != set(names.split()):
        raise RegistryError("unexpected registry fields")


def matches(value, pattern):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def text(value):
    return isinstance(value, str) and bool(value.strip())


def verify_evidence(root, binding):
    fields(binding, "path sha256")
    relative = binding["path"]
    if (
        not matches(relative, r"[a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)+\.(?:md|json)")
        or not relative.startswith(EVIDENCE_DIRS)
        or any(part in (".", "..") for part in relative.split("/"))
        or not matches(binding["sha256"], r"[a-f0-9]{64}")
    ):
        raise RegistryError("invalid evidence binding")
    path = root / relative
    if path.resolve(strict=True) != path:
        raise RegistryError("redirected evidence path")
    data = path.read_bytes().replace(b"\r\n", b"\n")
    if not data or hashlib.sha256(data).hexdigest() != binding["sha256"]:
        raise RegistryError("changed or empty evidence")
    return data


def source_identity(value):
    return tuple(value[name] for name in SOURCE_FIELDS)


def verify_fallback(root, source):
    if not source["sha256"]:
        raise RegistryError("project fallback requires an exact artifact")
    proof = json.loads(verify_evidence(root, source[FALLBACK]), object_pairs_hook=unique_object)
    fields(proof, "schema identity authorship")
    if (
        proof["schema"] != "fdec-project-fallback-review/v1"
        or proof["authorship"] != "independently-reviewed-project-human-authored"
        or proof["identity"] != {name: source[name] for name in SOURCE_FIELDS}
    ):
        raise RegistryError("project fallback review does not match the source")


def load_registry(root):
    root = root.resolve(strict=True)
    path = root / REGISTRY
    if path.resolve(strict=True) != path:
        raise RegistryError("redirected registry path")
    registry = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    fields(registry, "schema scope policy sources")
    if registry["schema"] != "fdec-audited-source-registry/v1" or registry["scope"] != SCOPE:
        raise RegistryError("unsupported schema or scope")
    if not isinstance(registry["sources"], list) or not registry["sources"]:
        raise RegistryError("empty or invalid source list")
    verify_evidence(root, registry["policy"])
    sources = {}
    for source in registry["sources"]:
        required = "dataset_id revision artifact sha256 author license evidence rights"
        fields(source, f"{required} {FALLBACK}" if isinstance(source, dict) and FALLBACK in source else required)
        dataset_id = source["dataset_id"]
        revision = source["revision"]
        artifact = source["artifact"]
        sha256 = source["sha256"]
        if (
            not matches(dataset_id, r"[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+")
            or not matches(revision, r"[a-f0-9]{40}")
            or dataset_id in sources
            or not text(source["author"])
            or not text(source["license"])
        ):
            raise RegistryError("invalid or duplicate source identity")
        if artifact is not None and (
            not matches(artifact, r"[a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)*")
            or any(part in (".", "..") for part in artifact.split("/"))
        ):
            raise RegistryError("invalid artifact path")
        if sha256 is not None and (artifact is None or not matches(sha256, r"[a-f0-9]{64}")):
            raise RegistryError("invalid artifact digest")
        evidence = source["evidence"]
        if not isinstance(evidence, list) or not evidence:
            raise RegistryError("source has no bound evidence")
        for binding in evidence:
            verify_evidence(root, binding)
        rights = source["rights"]
        if not isinstance(rights, dict) or not rights.keys() <= set(PURPOSES):
            raise RegistryError("unknown source purpose")
        for decision in rights.values():
            fields(decision, "status reason")
            if decision["status"] not in ("allowed", "denied", "pending") or not text(decision["reason"]):
                raise RegistryError("invalid rights decision")
        if FALLBACK in source:
            verify_fallback(root, source)
        sources[dataset_id] = source
    return sources


def make_plan(sources, requested, *, available=None):
    if requested is None:
        requested = [source_identity(source) for source in sources.values()]
    else:
        requested = list(requested)
        requested_ids = {identity[0] for identity in requested}
        requested.extend(
            source_identity(source) for source in sources.values()
            if FALLBACK in source and source["dataset_id"] not in requested_ids
        )
    primary, fallback, excluded = [], [], []
    seen = set()
    for index, (dataset_id, revision, artifact, sha256) in enumerate(requested):
        source = sources.get(dataset_id)
        if source is None:
            # Unknown identifiers and filenames may themselves contain private data.
            excluded.append({"request_index": index, "reason": "source_not_registered"})
            continue
        entry = {"request_index": index, "dataset_id": source["dataset_id"]}
        if (revision, artifact, sha256) != (source["revision"], source["artifact"], source["sha256"]):
            excluded.append({**entry, "reason": "source_identity_mismatch"})
            continue
        unmet = {}
        for purpose in PURPOSES:
            decision = source["rights"].get(purpose)
            if decision is None:
                unmet[purpose] = {"status": "missing", "reason": "no reviewed decision"}
            elif decision["status"] != "allowed":
                unmet[purpose] = decision
        if unmet:
            excluded.append({**entry, "reason": "required_purpose_not_allowed", "purposes": unmet})
        elif not source["sha256"]:
            excluded.append({**entry, "reason": "artifact_identity_incomplete"})
        elif dataset_id in seen:
            excluded.append({**entry, "reason": "source_already_admitted"})
        elif available is not None and source_identity(source) not in available:
            excluded.append({**entry, "reason": "source_not_available"})
        else:
            tier = fallback if FALLBACK in source else primary
            tier.append((entry, source))
            seen.add(dataset_id)
    if primary:
        excluded.extend({**entry, "reason": "eligible_primary_available"} for entry, _ in fallback)
    admitted = [source for _, source in primary or fallback]
    return {
        "schema": "fdec-source-admission-plan/v1",
        "scope": SCOPE,
        "required_purposes": PURPOSES,
        "status": "ready" if admitted else "insufficient_data",
        "admitted": admitted,
        "excluded": sorted(excluded, key=lambda entry: entry["request_index"]),
    }


class SelectionParser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, "Source selection rejected: expected --source ID REVISION ARTIFACT SHA256\n")


def main():
    parser = SelectionParser(description=__doc__)
    parser.add_argument(
        "--source", action="append", nargs=4, metavar=("ID", "REVISION", "ARTIFACT", "SHA256"),
        help="Evaluate one optional exact source. Repeat to select primary candidates.",
    )
    args = parser.parse_args()
    try:
        sources = load_registry(Path(__file__).resolve().parents[2])
        plan = make_plan(sources, args.source)
    except RegistryError as exc:
        print(f"Source registry rejected: {exc}", file=sys.stderr)
        return 2
    except (OSError, UnicodeError, json.JSONDecodeError):
        print("Source registry rejected: unreadable or invalid registry or evidence", file=sys.stderr)
        return 2
    print(json.dumps(plan, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
