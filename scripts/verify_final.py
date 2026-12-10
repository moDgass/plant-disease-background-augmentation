"""Verify saved final checkpoints against exported source-validation predictions."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import f1_score

from baseline import CLASSES, load_rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    expected = {r["id"]: r["label"] for r in load_rows("validation")}
    results = []
    for seed in (365, 366, 367):
        for condition in ("B", "C50", "C100"):
            directory = args.root / f"{condition}_seed{seed}"
            checkpoint = torch.load(directory / "best.pt", map_location="cpu", weights_only=False)
            config = checkpoint["config"]
            if config["seed"] != seed or config["condition"] != condition:
                raise ValueError(f"Incorrect checkpoint identity: {directory}")
            with (directory / "validation_predictions.csv").open(encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream))
            if len(rows) != len(expected) or {r["id"]: r["label"] for r in rows} != expected:
                raise ValueError(f"Validation cohort mismatch: {directory}")
            probabilities = np.asarray([[float(r[f"prob_{label}"]) for label in CLASSES] for r in rows])
            if not np.isfinite(probabilities).all() or not np.allclose(probabilities.sum(axis=1), 1):
                raise ValueError(f"Invalid probabilities: {directory}")
            predictions = [CLASSES[int(i)] for i in probabilities.argmax(axis=1)]
            if predictions != [r["prediction"] for r in rows]:
                raise ValueError(f"Prediction and probability mismatch: {directory}")
            score = float(f1_score([r["label"] for r in rows], predictions, labels=list(CLASSES),
                                   average="macro", zero_division=0))
            if abs(score - checkpoint["best"]) > 1e-12:
                raise ValueError(f"Saved validation score mismatch: {directory}")
            history = json.loads((directory / "history.json").read_text(encoding="utf-8"))
            if len(history) != config["epochs"]:
                raise ValueError(f"Incomplete training history: {directory}")
            results.append({"condition": condition, "seed": seed, "selected_epoch": checkpoint["epoch"] + 1,
                            "validation_macro_f1": score,
                            "epoch_seconds_sum": sum(h["epoch_seconds"] for h in history),
                            "checkpoint_sha256": hashlib.sha256((directory / "best.pt").read_bytes()).hexdigest(),
                            "replacements": sum(h["replacements"] for h in history),
                            "replacement_rate_all_images": sum(h["replacements"] for h in history) /
                                                           (len(history) * config["training_images"]),
                            "replacement_rate_eligible": sum(h["replacements"] for h in history) /
                                                         (len(history) * config["eligible_training_masks"])})
    output = args.root / "verification.json"
    output.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
