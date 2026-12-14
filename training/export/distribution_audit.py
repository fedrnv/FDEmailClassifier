"""Generate a private D011 audit from live authority and optionally a checkpoint."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import sys

from common import ROOT, ExportError, verify_candidate
from lineage import inputs, provenance, verify_checkpoint
import release_gate
import split_data as splits
import training_inputs

for directory in ("training/datasets", "training/manifests"):
    sys.path.append(str(ROOT / directory))
from corpus_lineage import fingerprint, summarize
from open_data_recipe import RecipeError, UNRESOLVED_OPTIONAL, check_source_inputs
from source_registry import PURPOSES, SCOPE, load_registry, make_plan, source_identity

POLICY = "docs/models/distribution-audit-policy-v1.json"
INFERENCE = "fdfiles_saas_inference"
DISTRIBUTION = "trained_weight_distribution"


class AuditError(ExportError):
    """Fixed diagnostic codes safe to show in the private CLI."""


def checked_inventory(args, registry):
    inventory = splits.read_inventory(args.inventory)
    approved = set()
    for row in splits.inventory_rows(inventory):
        identity = row["source"]
        source = registry.get(identity["dataset_id"])
        if source is None:
            raise AuditError("audit_inventory_source_unregistered")
        if source_identity(source) != source_identity(identity):
            raise AuditError("audit_inventory_source_identity_changed")
        status = source["rights"].get("commercial_training", {}).get("status")
        if status != "allowed":
            raise AuditError("audit_inventory_source_training_rights_not_allowed")
        approved.add(source_identity(source))
    # Metadata/receipt checks happen before the trainer replays source bodies.
    try:
        check_source_inputs(inventory, args.source_run, approved)
    except RecipeError:
        raise AuditError("audit_source_receipts_incomplete_or_changed") from None
    return splits.inventory_digest(inventory)


def reviewed_sources(snapshot, registry, train_counts):
    manifest = snapshot.split["manifest"]
    sources = {}
    counts = Counter()
    for row in splits.inventory_rows(snapshot.inventory):
        source = row["source"]
        digest = splits.digest(source)
        sources[digest] = source
        counts[digest] += 1
    grants = {}
    for grant in manifest["source_grants"]:
        grants.setdefault(grant["source_sha256"], {})[grant["purpose"]] = grant["audit_sha256"]
    result = []
    for digest, source in sorted(sources.items()):
        reviewed = registry[source["dataset_id"]]
        if (source_identity(reviewed) != source_identity(source)
                or reviewed["rights"].get("commercial_training", {}).get("status") != "allowed"):
            raise ExportError("training_source_authority_changed")
        result.append(dict(
            dataset_id=source["dataset_id"], revision=source["revision"], artifact_sha256=source["sha256"],
            source_identity_sha256=digest, inventory_rows=counts[digest], train_rows=train_counts[digest],
            training_license=reviewed["license"], source_audit_sha256=grants[digest],
            registry_review_sha256=splits.digest(reviewed),
            evidence_sha256=sorted(binding["sha256"] for binding in reviewed["evidence"]),
            reviewed_rights={purpose: reviewed["rights"].get(purpose, {}).get("status", "missing")
                             for purpose in PURPOSES},
        ))
    return result


def reviewed_model(policy_root, kind, subject, now):
    """The repository policy selects evidence. Private candidate files never do."""
    try:
        policy = splits.read_json(Path(policy_root) / POLICY, 100_000)
        if (set(policy) != {"schema", "scope", "commercial_inference", "quality"}
                or policy["schema"] != "fdec-distribution-audit-policy/v1" or policy["scope"] != SCOPE):
            raise ValueError()
        matches = [entry for entry in policy[kind] if entry["subject"] == subject]
        if not matches:
            return None
        entry, = matches
        if set(entry) != {"subject", "review"}:
            raise ValueError()
        review_path = release_gate.binding(policy_root, entry["review"], suffix="json")
        raw = splits.read_bytes(review_path, 100_000)
        if hashlib.sha256(raw).hexdigest() != entry["review"]["sha256"]:
            raise ValueError()
        review = splits.strict_json(raw.decode("utf-8-sig"))
        required = {"schema", "kind", "status", "subject", "reviewer", "reviewed_at", "evidence"}
        if kind == "quality":
            required.add("cohorts")
        if (set(review) != required or review["schema"] != "fdec-distribution-audit-review/v1"
                or review["kind"] != kind or review["subject"] != subject or review["status"] != "accepted"
                or not isinstance(review["reviewer"], str) or not review["reviewer"].strip()
                or splits.utc(review["reviewed_at"]) > now
                or not isinstance(review["evidence"], list) or not review["evidence"]):
            raise ValueError()
        if kind == "quality" and (not isinstance(review["cohorts"], list)
                                  or not review["cohorts"] or not set(review["cohorts"]) <= {"synthetic", "real_email"}):
            raise ValueError()
        for binding in review["evidence"]:
            release_gate.binding(policy_root, binding, suffix="md")
        return entry["review"]["sha256"], review.get("cohorts", [])
    except Exception:
        return None


def source_decision(sources, purpose):
    unmet = {item["dataset_id"]: item["reviewed_rights"][purpose]
             for item in sources if item["train_rows"] and item["reviewed_rights"][purpose] != "allowed"}
    return dict(status="blocked", reason="train_source_rights_not_allowed", sources=unmet) if unmet else None


def unavailable(reason):
    return dict(status="blocked", reason=reason)


def ignored_sources(registry):
    plan = make_plan(registry, None)
    # A decision's free text and the artifact name are not copied into the report.
    exceptions = {row["dataset_id"]: row for row in plan["excluded"] if "dataset_id" in row}
    result = []
    for dataset_id in sorted(registry):
        row = exceptions.get(dataset_id, {"reason": "not_in_admitted_inventory"})
        result.append(dict(dataset_id=dataset_id, reason=row["reason"],
                           purposes={purpose: value["status"] for purpose, value in row.get("purposes", {}).items()}))
    return result


def run(args, *, policy_root=ROOT, key=None, now=None):
    if not args.opt_in:
        raise AuditError("audit_opt_in_required")
    registry = load_registry(policy_root)
    report = dict(schema="fdec-training-distribution-audit/v1", status="insufficient_data",
                  corpus=None, sources=[], excluded_optional_sources=ignored_sources(registry),
                  unresolved_optional_source_families=[item["source_family"] for item in UNRESOLVED_OPTIONAL])
    card = dict(schema="fdec-private-model-card/v1", model_family="FDEmailClassifier",
                checkpoint=None, quality=dict(status="unverified", reviewed_cohorts=[], real_email="unverified"),
                commercial_inference=unavailable("insufficient_data"),
                public_weight_distribution=unavailable("insufficient_data"), published=False)
    report["model_card"] = card
    if not any((args.inventory, args.consent, args.split_dir, args.annotations, args.prompt, args.source_run,
                args.checkpoint, args.model_dir, args.candidate_dir)):
        return report
    if (not all((args.inventory, args.consent, args.split_dir, args.annotations, args.prompt, args.source_run))
            or bool(args.checkpoint) != bool(args.model_dir) or (args.candidate_dir and not args.checkpoint)):
        raise AuditError("audit_inputs_incomplete")

    initial = checked_inventory(args, registry)
    if key is None:
        key = splits.authority_key()
    admission = dict(inputs(args, key), policy_root=policy_root, now=now)
    snapshot = training_inputs.admit(**admission)
    lineage = provenance(snapshot)
    if lineage["inventory_sha256"] != initial:
        raise ExportError("audit_inventory_changed")
    corpus, counts = summarize(snapshot, key)
    used = reviewed_sources(snapshot, registry, counts)
    report.update(status="audited", corpus=corpus, sources=used)
    used_ids = {row["dataset_id"] for row in used}
    report["excluded_optional_sources"] = [row for row in report["excluded_optional_sources"]
                                           if row["dataset_id"] not in used_ids]
    report["training_authority_hmac_sha256"] = fingerprint(key, b"authority", [lineage])
    card.update(commercial_inference=unavailable("checkpoint_required"),
                public_weight_distribution=unavailable("checkpoint_required"))

    def current_check(expected):
        if (expected != lineage or load_registry(policy_root) != registry
                or checked_inventory(args, registry) != initial):
            raise ExportError("audit_training_authority_changed")
        training_inputs.recheck(snapshot, key=key, policy_root=policy_root, now=now)

    if args.checkpoint:
        audit_checkpoint(args, snapshot, key, policy_root, now, card, used, current_check)
    current_check(lineage)
    if provenance(training_inputs.admit(**admission)) != lineage or load_registry(policy_root) != registry:
        raise ExportError("audit_training_provenance_changed")
    return report


def audit_checkpoint(args, snapshot, key, policy_root, now, card, sources, current_check):
    context, base, checkpoint_hash, step = verify_checkpoint(
        args, snapshot, key, policy_root=policy_root, now=now, allow_mlx=True
    )
    if step < 1:
        card.update(commercial_inference=unavailable("checkpoint_has_no_training_steps"),
                    public_weight_distribution=unavailable("checkpoint_has_no_training_steps"))
        return
    base_hash = next(row["digest"] for row in base["files"] if row["path"] == "model.safetensors")
    card["checkpoint"] = dict(metadata_sha256=checkpoint_hash, step=step, trainer_schema=context["schema"],
                              base_model_id=base["model_id"], base_model_revision=base["revision"],
                              base_model_sha256=base_hash)
    now = datetime.now(timezone.utc) if now is None else now
    inference = source_decision(sources, INFERENCE)
    if inference is None:
        subject = dict(checkpoint_metadata_sha256=checkpoint_hash, base_model_sha256=base_hash)
        review = reviewed_model(policy_root, "commercial_inference", subject, now)
        inference = (dict(status="reviewed_eligible", review_sha256=review[0]) if review
                     else unavailable("commercial_inference_review_not_cleared"))
    card["commercial_inference"] = inference
    card["public_weight_distribution"] = distribution(
        args, snapshot, key, policy_root, now, card, sources, current_check
    )


def distribution(args, snapshot, key, policy_root, now, card, sources, current_check):
    unmet = source_decision(sources, DISTRIBUTION)
    if unmet:
        return unmet
    if not args.candidate_dir:
        return unavailable("verified_export_candidate_required")
    try:
        directory = Path(args.candidate_dir)
        expected = provenance(snapshot)
        manifest = verify_candidate(directory, key=key)
        receipt = splits.read_json(directory / "receipt.json", 4096)
        checkpoint = card["checkpoint"]
        context = manifest["context"]
        if (checkpoint["trainer_schema"] != "fdec-peft-run-context/v1"
                or context["checkpoint_metadata_sha256"] != checkpoint["metadata_sha256"]
                or context["base_model_sha256"] != checkpoint["base_model_sha256"]
                or context["training_provenance"] != expected):
            return unavailable("export_checkpoint_binding_changed")
        gate = release_gate.check(directory, key=key, current_check=current_check, policy_root=policy_root)
        identity = gate["manifest_sha256"]
        if identity != receipt["manifest_sha256"] or verify_candidate(directory, key=key) != manifest:
            return unavailable("export_candidate_changed")
    except Exception:
        return unavailable("public_weight_release_gate_not_cleared")
    subject = dict(candidate_manifest_sha256=identity, checkpoint_metadata_sha256=checkpoint["metadata_sha256"])
    quality = reviewed_model(policy_root, "quality", subject, now)
    if quality is None:
        return unavailable("independent_quality_review_not_cleared")
    quality_hash, cohorts = quality
    card["quality"] = dict(status="reviewed", reviewed_cohorts=sorted(set(cohorts)),
                           real_email="reviewed" if "real_email" in cohorts else "unverified",
                           review_sha256=quality_hash)
    return dict(status="eligible_for_operator_review", manifest_sha256=identity, release_audit_sha256=gate["audit_sha256"])
