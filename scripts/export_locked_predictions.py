"""Export the locked models' holdout and external predictions without scoring."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import torch

from baseline import CLASSES, MANIFEST, features, load_rows
from cnn import image_tensor, make_model

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "outputs" / "final_matched_20261126"
BASELINE = ROOT / "outputs" / "baseline_full_20261126"
OUTPUT = ROOT / "outputs" / "locked_evaluation_20261127" / "predictions"
MANIFEST_HASH = "231da03cd1a7bc8d93f6b0c179b1519c68b3401b4cbecb2396fa16b016f72db9"
INVENTORY_HASH = "3cafe1f5eb3d234e2870ff607ab0f9fb4f018c208ad4241cbeb3a3bd557aac86"
EXPECTED_COUNTS = {"holdout": (148, 284, 320, 264), "external_test": (8, 10, 5, 9)}


def save_predictions(path: Path, split: str, rows: list[dict[str, str]], probs: np.ndarray) -> None:
    if probs.shape != (len(rows), len(CLASSES)) or not np.isfinite(probs).all():
        raise ValueError(f"Invalid probabilities: {path}")
    if (probs < 0).any() or (probs > 1).any() or not np.allclose(probs.sum(axis=1), 1, atol=1e-6):
        raise ValueError(f"Probabilities do not sum to one: {path}")
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["id", "split", "label", "prediction"] + [f"prob_{c}" for c in CLASSES])
        for row, values in zip(rows, probs, strict=True):
            writer.writerow([row["id"], split, row["label"], CLASSES[int(values.argmax())], *values.tolist()])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUTPUT)
    args = parser.parse_args()
    torch.set_num_threads(2)
    if hashlib.sha256(MANIFEST.read_bytes()).hexdigest() != MANIFEST_HASH:
        raise ValueError("Frozen manifest hash mismatch")
    cohorts = {split: load_rows(split) for split in EXPECTED_COUNTS}
    for split, rows in cohorts.items():
        if len({r["id"] for r in rows}) != len(rows):
            raise ValueError(f"Duplicate IDs in {split}")
        if tuple(sum(r["label"] == label for r in rows) for label in CLASSES) != EXPECTED_COUNTS[split]:
            raise ValueError(f"Unexpected class counts in {split}")
    records = json.loads((RUNS / "verification.json").read_text(encoding="utf-8"))
    if {(r["condition"], r["seed"]) for r in records} != {
        (condition, seed) for condition in ("B", "C50", "C100") for seed in (365, 366, 367)
    } or len(records) != 9:
        raise ValueError("Expected exactly nine verified runs")
    if args.out.exists():
        raise FileExistsError(f"Refusing to overwrite predictions: {args.out}")
    args.out.mkdir(parents=True)

    baseline_config = json.loads((BASELINE / "config_and_validation.json").read_text(encoding="utf-8"))
    if baseline_config["manifest_sha256"] != MANIFEST_HASH or tuple(baseline_config["classes"]) != CLASSES:
        raise ValueError("Baseline metadata mismatch")
    baseline = joblib.load(BASELINE / "baseline.joblib")
    if list(baseline.classes_) != list(range(len(CLASSES))):
        raise ValueError("Baseline class order mismatch")
    for split, rows in cohorts.items():
        probs = baseline.predict_proba(np.stack([features(row) for row in rows]))
        save_predictions(args.out / f"A_{split}.csv", split, rows, probs)
        print(f"Saved A {split}: {len(rows)}", flush=True)

    for record in records:
        condition, seed = record["condition"], record["seed"]
        path = RUNS / f"{condition}_seed{seed}" / "best.pt"
        if hashlib.sha256(path.read_bytes()).hexdigest() != record["checkpoint_sha256"]:
            raise ValueError(f"Checkpoint hash mismatch: {path}")
        checkpoint = torch.load(path, map_location="cpu", weights_only=False)
        config = checkpoint["config"]
        if (config["condition"], config["seed"], config["manifest_sha256"], config["mask_inventory_sha256"],
                tuple(config["classes"]), checkpoint["epoch"] + 1) != (
                condition, seed, MANIFEST_HASH, INVENTORY_HASH, CLASSES, record["selected_epoch"]):
            raise ValueError(f"Checkpoint identity mismatch: {path}")
        model = make_model(False)
        model.load_state_dict(checkpoint["model"])
        model.eval()
        for split, rows in cohorts.items():
            arrays = []
            with torch.inference_mode():
                for start in range(0, len(rows), 16):
                    batch = torch.stack([image_tensor(row, False, 0, 0, 0, 0, {})[0]
                                         for row in rows[start:start + 16]])
                    arrays.append(model(batch).softmax(dim=1).cpu().numpy())
            save_predictions(args.out / f"{condition}_seed{seed}_{split}.csv", split, rows,
                             np.concatenate(arrays))
            print(f"Saved {condition}/{seed} {split}: {len(rows)}", flush=True)


if __name__ == "__main__":
    main()
