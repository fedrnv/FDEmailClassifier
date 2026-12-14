"""Private deterministic identities from an already admitted training split."""
from collections import Counter, defaultdict
import hashlib
import hmac

import split_data as splits


def fingerprint(key, domain, rows):
    """Domain-separated aggregate, never a public lookup hash for an email."""
    digest = hmac.new(key, b"fdec-d011-corpus/v1\0" + domain + b"\0", hashlib.sha256)
    for row in rows:
        digest.update(splits.canonical_json(row).encode("utf-8") + b"\n")
    return digest.hexdigest()


def summarize(snapshot, key):
    manifest = snapshot.split["manifest"]
    assignments = {row["record_id"]: row for row in manifest["assignments"] if row["split"] == "train"}
    records = {row["record_id"]: row for row in splits.inventory_rows(snapshot.inventory)
               if row["record_id"] in assignments}
    groups = defaultdict(list)
    counts, contents = Counter(), Counter()
    for rid, record in sorted(records.items()):
        assignment = assignments[rid]
        groups[assignment["group_id"]].append(assignment)
        counts[assignment["source_sha256"]] += 1
        contents[record["content_sha256"]] += 1
    corpus = {
        "train_rows": len(assignments),
        "rows_hmac_sha256": fingerprint(key, b"rows", (
            (row, snapshot.texts[row["record_id"]]) for row in sorted(snapshot.rows, key=lambda row: row["record_id"])
        )),
        "dedup_lineage": {
            "policy": "signed-split-source-content-thread-family-near-duplicate-components",
            "policy_sha256": splits.digest([manifest["implementation_sha256"], manifest["feature_policy"]]),
            "train_components": len(groups),
            "train_component_size_counts": {str(size): count for size, count in Counter(map(len, groups.values())).items()},
            "represented_source_rows": sum(len(row["provenance"]["source_rows"]) for row in records.values()),
            "train_distinct_normalized_contents": len(contents),
            "train_exact_duplicate_rows": sum(count - 1 for count in contents.values()),
            "consent_excluded_inventory_rows": len(manifest["excluded_record_ids"]),
            "membership_hmac_sha256": fingerprint(key, b"dedup", (
                (group, members) for group, members in sorted(groups.items())
            )),
        },
    }
    return corpus, counts
