"""Fit and evaluate the source-only color/LBP logistic-regression baseline."""

import argparse
import csv
import hashlib
import json
import time
import warnings
from pathlib import Path

import joblib
import numpy as np
from PIL import Image
from skimage.color import rgb2gray
from skimage.feature import local_binary_pattern
from sklearn.linear_model import LogisticRegression
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from audit_masks import CHECKSUM, MANIFEST, ROOT
from provenance import code_identity

CLASSES = ("early_blight", "late_blight", "bacterial_spot", "septoria_leaf_spot")


def load_rows(split: str, limit: int | None = None) -> list[dict[str, str]]:
    if hashlib.sha256(MANIFEST.read_bytes()).hexdigest() != CHECKSUM.read_text(encoding="utf-8").split()[0]:
        raise RuntimeError("Manifest checksum mismatch")
    with MANIFEST.open(encoding="utf-8", newline="") as stream:
        rows = [r for r in csv.DictReader(stream) if r["split"] == split]
    if not rows or any(r["label"] not in CLASSES for r in rows):
        raise ValueError(f"No valid rows for split {split}")
    if limit is not None:
        if limit < 1:
            raise ValueError("Per-class limit must be positive")
        rows = [r for label in CLASSES for r in [x for x in rows if x["label"] == label][:limit]]
    return rows


def features(row: dict[str, str]) -> np.ndarray:
    path = ROOT / row["local_path"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
        raise RuntimeError(f"Image hash mismatch: {path}")
    with Image.open(path) as image:
        rgb = np.asarray(image.convert("RGB").resize((224, 224), Image.Resampling.BILINEAR))
    colors = [np.histogram(rgb[:, :, i], bins=16, range=(0, 256))[0] / (224 * 224)
              for i in range(3)]
    gray = np.asarray(np.round(rgb2gray(rgb) * 255), dtype=np.uint8)
    lbp = local_binary_pattern(gray, 8, 1, method="uniform")
    texture = np.histogram(lbp, bins=np.arange(11))[0] / (224 * 224)
    return np.concatenate([*colors, texture])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=365)
    parser.add_argument("--limit-per-class", type=int, help="Source-only smoke test, not a full run")
    args = parser.parse_args()
    started = time.perf_counter()
    if args.out.exists() and any(args.out.iterdir()):
        raise FileExistsError(f"Output directory is not empty: {args.out}")
    train = load_rows("train", args.limit_per_class)
    validation = load_rows("validation", args.limit_per_class)
    x_train = np.stack([features(r) for r in train])
    x_val = np.stack([features(r) for r in validation])
    y_train = np.array([CLASSES.index(r["label"]) for r in train])
    y_val = np.array([CLASSES.index(r["label"]) for r in validation])
    if set(y_train) != set(range(len(CLASSES))):
        raise ValueError("Training sample must contain all classes")
    trials = []
    best = None
    for c in (0.01, 0.1, 1.0, 10.0):
        model = make_pipeline(StandardScaler(), LogisticRegression(C=c, max_iter=1000, random_state=args.seed))
        with warnings.catch_warnings():
            warnings.simplefilter("error", ConvergenceWarning)
            model.fit(x_train, y_train)
        score = float(f1_score(y_val, model.predict(x_val), labels=list(range(4)), average="macro", zero_division=0))
        trials.append({"C": c, "validation_macro_f1": score})
        if best is None or score > best[0]:
            best = (score, c, model)
    if best is None:
        raise RuntimeError("No baseline candidate fitted")
    args.out.mkdir(parents=True, exist_ok=True)
    joblib.dump(best[2], args.out / "baseline.joblib")
    loaded = joblib.load(args.out / "baseline.joblib")
    if not np.array_equal(best[2].predict(x_val), loaded.predict(x_val)):
        raise RuntimeError("Saved baseline predictions differ after reload")
    metadata = {"classes": CLASSES, "manifest_sha256": hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),
                "seed": args.seed, "limit_per_class": args.limit_per_class, "train_count": len(train),
                "validation_count": len(validation), "selected_C": best[1], "trials": trials,
                "runtime_seconds": time.perf_counter() - started, "code_identity": code_identity()}
    (args.out / "config_and_validation.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
