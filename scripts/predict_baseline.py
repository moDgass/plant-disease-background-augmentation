"""Export stable-ID baseline predictions for one frozen usable split."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np

from baseline import CLASSES, MANIFEST, features, load_rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--split", choices=("validation", "holdout", "external_test"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--limit-per-class", type=int)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"Refusing to overwrite predictions: {args.output}")
    config = json.loads((args.model_dir / "config_and_validation.json").read_text(encoding="utf-8"))
    if config["manifest_sha256"] != hashlib.sha256(MANIFEST.read_bytes()).hexdigest():
        raise RuntimeError("Model and current manifest differ")
    if tuple(config["classes"]) != CLASSES:
        raise RuntimeError("Model class order differs")
    model = joblib.load(args.model_dir / "baseline.joblib")
    rows = load_rows(args.split, args.limit_per_class)
    probabilities = model.predict_proba(np.stack([features(row) for row in rows]))
    if list(model.classes_) != list(range(len(CLASSES))) or not np.isfinite(probabilities).all():
        raise RuntimeError("Invalid model class order or probabilities")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["id", "split", "label", "prediction"] +
                                [f"prob_{name}" for name in CLASSES], lineterminator="\n")
        writer.writeheader()
        for row, probs in zip(rows, probabilities, strict=True):
            output = {"id": row["id"], "split": args.split, "label": row["label"],
                      "prediction": CLASSES[int(np.argmax(probs))]}
            output.update({f"prob_{name}": float(value) for name, value in zip(CLASSES, probs, strict=True)})
            writer.writerow(output)
    print(f"Exported {len(rows)} predictions to {args.output}")


if __name__ == "__main__":
    main()
