"""Freeze a deterministic, group-conservative manifest from the reviewed audit."""

import csv
import hashlib
import random
from collections import Counter, defaultdict
from pathlib import Path

from audit_images import OUT, PV, PV_REV, git_blob_id, git_tree, write_csv

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "data" / "manifests"
SEED = 365
SPLITS = ("train", "validation", "holdout")
FRACTIONS = (0.70, 0.15, 0.15)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def main() -> None:
    inventory = read_csv(OUT / "inventory.csv")
    candidates = read_csv(OUT / "duplicate_candidates.csv")
    reviews = read_csv(OUT / "duplicate_review.csv")
    exclusions = read_csv(OUT / "target_exclusions.csv")
    rows = {r["id"]: dict(r) for r in inventory}
    if len(rows) != len(inventory):
        raise RuntimeError("Inventory contains duplicate IDs")
    if any(r["decode_error"] for r in inventory):
        raise RuntimeError("Decode failures require explicit review before freezing")
    for row in inventory:
        path = ROOT / row["local_path"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            raise RuntimeError(f"Image changed since the audit: {path}")
    pairs = {(r["id_a"], r["id_b"]): r for r in candidates}
    reviewed = {(r["id_a"], r["id_b"]): r for r in reviews}
    if len(pairs) != len(candidates) or len(reviewed) != len(reviews) or pairs.keys() != reviewed.keys():
        raise RuntimeError("Every duplicate candidate must have exactly one review")
    target_exclusions = {r["id"]: r["reason"] for r in exclusions}
    if len(target_exclusions) != len(exclusions) or any(
        not reason or ident not in rows or rows[ident]["dataset"] != "plantdoc_test"
        for ident, reason in target_exclusions.items()
    ):
        raise RuntimeError("Invalid target exclusion decisions")
    duplicate_exclusions = {}
    source_pairs = []
    for pair, candidate in pairs.items():
        a, b = (rows[ident] for ident in pair)
        decision = reviewed[pair]["decision"]
        if not reviewed[pair]["note"]:
            raise RuntimeError(f"Missing duplicate review note: {pair}")
        if a["dataset"] == b["dataset"] == "plantvillage":
            if a["label"] != b["label"]:
                raise RuntimeError(f"Cross-label source pair requires review: {pair}")
            source_pairs.append(pair)
            if candidate["exact_sha256"] == "true":
                if decision != "exact_duplicate":
                    raise RuntimeError(f"Exact source pair not resolved: {pair}")
                duplicate_exclusions[max(pair)] = f"byte_duplicate_of:{min(pair)}"
            elif decision != "group_together":
                raise RuntimeError(f"Near source pair not grouped: {pair}")
        elif "plantvillage" in (a["dataset"], b["dataset"]):
            raise RuntimeError(f"Cross-dataset source match requires resolution: {pair}")
        elif decision not in ("same_source_photo", "conflicting_labels", "exact_cross_split"):
            raise RuntimeError(f"Unresolved PlantDoc pair: {pair}")
        if decision == "conflicting_labels":
            target = next(r for r in (a, b) if r["dataset"] == "plantdoc_test")
            if target["id"] not in target_exclusions:
                raise RuntimeError(f"Conflicting target label is not excluded: {pair}")

    # This map entry has a conflicted-copy suffix but the same source filename.
    early_csv = PV / "leaf_grouping" / "filtered_leafmaps" / "Tomato___Early_blight.csv"
    tree = git_tree(PV, PV_REV)
    if git_blob_id(early_csv.read_bytes()) != tree["leaf_grouping/filtered_leafmaps/Tomato___Early_blight.csv"]:
        raise RuntimeError("Early blight leaf metadata differs from pinned revision")
    matches = [
        r for r in read_csv(early_csv)
        if r["File Name"] == "RS_Erly.B 6341 (Kelsee Baranowski's conflicted copy 2015-10-06).JPG"
    ]
    if len(matches) != 1 or matches[0]["Leaf #"] != "2.0":
        raise RuntimeError("Cannot verify early blight leaf metadata correction")

    groups = {}
    parent = {}
    for row in inventory:
        if row["dataset"] != "plantvillage":
            continue
        ident = row["id"]
        source = row["source_group"]
        status = row["group_status"]
        if row["original_path"].endswith("___RS_Erly.B 6341.JPG"):
            if status != "unknown":
                raise RuntimeError("Unexpected early blight metadata state")
            source = "Tomato___Early_blight:::2.0"
            status = "upstream_leaf_map_conflicted_name"
        group = f"leaf:{source}" if source else f"unknown_pool:{row['label']}"
        groups[ident] = (group, source, status)
        parent.setdefault(group, group)

    def find(group: str) -> str:
        while parent[group] != group:
            group = parent[group]
        return group

    for a, b in source_pairs:
        ga, gb = find(groups[a][0]), find(groups[b][0])
        if ga != gb:
            parent[max(ga, gb)] = min(ga, gb)

    grouped = defaultdict(list)
    for ident, (group, _, _) in groups.items():
        if ident not in duplicate_exclusions:
            grouped[find(group)].append(ident)
    group_split = {}
    rng = random.Random(SEED)
    for label in sorted({r["label"] for r in inventory if r["dataset"] == "plantvillage"}):
        label_groups = [g for g, ids in grouped.items() if rows[ids[0]]["label"] == label]
        if any(rows[ident]["label"] != label for group in label_groups for ident in grouped[group]):
            raise RuntimeError("A source group spans different labels")
        total = sum(len(grouped[g]) for g in label_groups)
        counts = dict.fromkeys(SPLITS, 0)
        forced = [g for g in label_groups if any(groups[i][2] == "unknown" for i in grouped[g])]
        for group in forced:
            group_split[group] = "train"
            counts["train"] += len(grouped[group])
        remaining = sorted(set(label_groups) - set(forced))
        rng.shuffle(remaining)
        for group in remaining:
            split = max(SPLITS, key=lambda s: total * FRACTIONS[SPLITS.index(s)] - counts[s])
            group_split[group] = split
            counts[split] += len(grouped[group])
        if any(counts[s] == 0 for s in SPLITS):
            raise RuntimeError(f"Missing source class support: {label}: {counts}")

    output = []
    for row in inventory:
        row = dict(row)
        ident = row["id"]
        row["group_id"] = ""
        row["split"] = ""
        row["exclusion_reason"] = ""
        if row["dataset"] == "plantvillage":
            group, source, status = groups[ident]
            row["source_group"] = source
            row["group_status"] = status
            row["group_id"] = find(group)
            if ident in duplicate_exclusions:
                row["split"] = "excluded"
                row["exclusion_reason"] = duplicate_exclusions[ident]
            else:
                row["split"] = group_split[find(group)]
        elif row["dataset"] == "plantdoc_train_audit_only":
            row["group_id"] = f"unknown_singleton:{ident}"
            row["split"] = "excluded"
            row["exclusion_reason"] = "published_plantdoc_train_not_used"
        else:
            row["group_id"] = f"unknown_singleton:{ident}"
            if ident in target_exclusions:
                row["split"] = "excluded"
                row["exclusion_reason"] = target_exclusions[ident]
            else:
                row["split"] = "external_test"
        output.append(row)

    retained = [r for r in output if r["split"] != "excluded"]
    group_splits = defaultdict(set)
    sha_splits = defaultdict(set)
    for row in retained:
        if row["dataset"] == "plantvillage":
            group_splits[row["group_id"]].add(row["split"])
        sha_splits[row["sha256"]].add(row["split"])
    if any(len(s) != 1 for s in group_splits.values()) or any(len(s) != 1 for s in sha_splits.values()):
        raise RuntimeError("Known source group or exact hash spans retained splits")
    for a, b in pairs:
        if rows[a]["dataset"] == "plantvillage" and rows[b]["dataset"] == "plantvillage":
            if a not in duplicate_exclusions and b not in duplicate_exclusions:
                if group_split[find(groups[a][0])] != group_split[find(groups[b][0])]:
                    raise RuntimeError("Reviewed source pair crosses splits")

    DEST.mkdir(parents=True, exist_ok=True)
    manifest = DEST / "manifest.csv"
    write_csv(manifest, list(output[0]), output)
    digest = hashlib.sha256(manifest.read_bytes()).hexdigest()
    checksum = DEST / "manifest.sha256"
    text = f"{digest}  manifest.csv\n"
    if checksum.exists() and checksum.read_text(encoding="utf-8") != text:
        raise RuntimeError("Refusing to overwrite an existing manifest checksum")
    checksum.write_text(text, encoding="utf-8", newline="\n")
    counts = Counter((r["label"], r["split"]) for r in output)
    for label in sorted({r["label"] for r in output}):
        print(label, " ".join(f"{split}={counts[label, split]}" for split in (*SPLITS, "external_test", "excluded")))
    print(f"Manifest SHA-256: {digest}")
    print(f"Reviewed candidate pairs: {len(pairs)}; source group and retained byte-hash split checks passed.")


if __name__ == "__main__":
    main()
