"""Generate paper tables from locked analysis artifacts, with integrity checks."""

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import accuracy_score, f1_score

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"
ANALYSIS = ROOT / "outputs" / "locked_evaluation_20261127" / "analysis_final"
RUNS = ROOT / "outputs" / "final_matched_20261126"
CLASSES = ("early_blight", "late_blight", "bacterial_spot", "septoria_leaf_spot")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    if digest(ROOT / "data" / "manifests" / "manifest.csv") != \
            "231da03cd1a7bc8d93f6b0c179b1519c68b3401b4cbecb2396fa16b016f72db9":
        raise ValueError("Manifest differs from the frozen experiment")
    if digest(ROOT / "data" / "audit" / "mask_v3_inventory.csv") != \
            "3cafe1f5eb3d234e2870ff607ab0f9fb4f018c208ad4241cbeb3a3bd557aac86":
        raise ValueError("Mask inventory differs from the frozen experiment")
    hashes = json.loads((ANALYSIS / "prediction_sha256.json").read_text(encoding="utf-8"))
    for path, expected in hashes.items():
        if digest(ROOT / path) != expected:
            raise ValueError(f"Prediction hash mismatch: {path}")
    with (ANALYSIS / "model_comparison.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    metrics = {(r["model"], r["split"]): r for r in rows}
    with (ROOT / "data" / "manifests" / "manifest.csv").open(encoding="utf-8", newline="") as stream:
        manifest = list(csv.DictReader(stream))
    expected_counts = {"train": (700, 1333, 1487, 1239), "validation": (152, 284, 320, 268),
                       "holdout": (148, 284, 320, 264), "external_test": (8, 10, 5, 9)}
    for split, expected in expected_counts.items():
        cohort = [r for r in manifest if r["split"] == split]
        if (len(cohort) != len({r["id"] for r in cohort}) or
                tuple(sum(r["label"] == c for r in cohort) for c in CLASSES) != expected):
            raise ValueError(f"Unexpected manifest cohort: {split}")
        if split == "train":
            continue
        by_id = {r["id"]: r["label"] for r in cohort}
        for model in ["A"] + [f"{c}_seed{s}" for s in (365, 366, 367) for c in ("B", "C50", "C100")]:
            if split == "validation":
                pred_path = (ROOT / "outputs" / "baseline_full_20261126" / "validation_reload_predictions.csv"
                             if model == "A" else RUNS / model / "validation_predictions.csv")
            else:
                pred_path = ROOT / "outputs" / "locked_evaluation_20261127" / "predictions" / f"{model}_{split}.csv"
            with pred_path.open(encoding="utf-8", newline="") as stream:
                predictions = list(csv.DictReader(stream))
            if (len(predictions) != len(by_id) or len({r["id"] for r in predictions}) != len(by_id)
                    or {r["id"]: r["label"] for r in predictions} != by_id):
                raise ValueError(f"Prediction cohort mismatch: {pred_path}")
            y = [r["label"] for r in predictions]
            p = [r["prediction"] for r in predictions]
            result = metrics[model, split]
            if (not np.isclose(float(result["accuracy"]), accuracy_score(y, p), atol=1e-12, rtol=0)
                    or not np.isclose(float(result["macro_f1"]),
                                      f1_score(y, p, labels=CLASSES, average="macro", zero_division=0),
                                      atol=1e-12, rtol=0)):
                raise ValueError(f"Metric mismatch: {pred_path}")
    with (ROOT / "data" / "audit" / "mask_v3_inventory.csv").open(encoding="utf-8", newline="") as stream:
        masks = list(csv.DictReader(stream))
    if tuple(sum(r["status"] == "eligible" and r["label"] == c for r in masks) for c in CLASSES) != \
            (497, 1160, 1339, 1162):
        raise ValueError("Mask eligibility counts differ")
    statuses = Counter(r["status"] for r in masks)
    if statuses != {"eligible": 4158, "dark_region_outside_mask": 542,
                    "alignment_mismatch": 48, "mask_too_large": 10,
                    "too_little_segmented_foreground": 1}:
        raise ValueError("Mask rejection counts differ")
    with (ANALYSIS / "matched_errors.csv").open(encoding="utf-8", newline="") as stream:
        errors = list(csv.DictReader(stream))
    for treatment, expected in {
        "C50": {"early_blight": (1, 6), "septoria_leaf_spot": (4, 0)},
        "C100": {"early_blight": (2, 11), "septoria_leaf_spot": (5, 1)},
    }.items():
        for label, totals in expected.items():
            subset = [r for r in errors if r["treatment"] == treatment and r["label"] == label]
            if (sum(int(r["wins"]) for r in subset), sum(int(r["losses"]) for r in subset)) != totals:
                raise ValueError(f"Matched error counts differ: {treatment} {label}")
    fig, ax = plt.subplots(figsize=(3.45, 2.85))
    for seed in (365, 366, 367):
        ax.plot([0, 50, 100], [float(metrics[f"{condition}_seed{seed}", "external_test"]["macro_f1"])
                                for condition in ("B", "C50", "C100")],
                marker="o", markersize=3.5, linewidth=1.0, label=f"Seed {seed}")
    means = [np.mean([float(metrics[f"{condition}_seed{seed}", "external_test"]["macro_f1"])
                      for seed in (365, 366, 367)]) for condition in ("B", "C50", "C100")]
    ax.plot([0, 50, 100], means, color="black", marker="D", markersize=3.5, linewidth=1.7, label="Mean")
    ax.set(xlabel="Replacement probability among eligible (%)", ylabel="PlantDoc macro-F1",
           xticks=[0, 50, 100], ylim=(0, 1))
    ax.tick_params(labelsize=8)
    ax.xaxis.label.set_size(8)
    ax.yaxis.label.set_size(8)
    ax.grid(alpha=0.25)
    ax.legend(fontsize=7, ncol=2, loc="upper center", frameon=False)
    fig.tight_layout()
    fig.savefig(PAPER / "figures" / "replacement_frequency.png", dpi=300)
    plt.close(fig)
    lines = []
    for model in ["A"] + [f"{c}_seed{s}" for s in (365, 366, 367) for c in ("B", "C50", "C100")]:
        r = [metrics[model, split] for split in ("validation", "holdout", "external_test")]
        name = model.replace("_seed", "/")
        lines.append(f"{name} & {float(r[0]['macro_f1']):.4f} & {float(r[1]['macro_f1']):.4f} & "
                     f"{float(r[2]['macro_f1']):.4f} & {float(r[2]['accuracy']):.4f} \\\\")
    (PAPER / "model_rows.tex").write_text("\n".join(lines) + "\n\\bottomrule\n", encoding="utf-8")
    comparisons = json.loads((ANALYSIS / "paired_comparisons.json").read_text(encoding="utf-8"))
    lines = []
    for split in ("holdout", "external_test"):
        for condition in ("C50", "C100"):
            result = next(r for r in comparisons["comparisons"] if r["split"] == split
                          and r["comparison"] == f"{condition} - B")
            differences = result["seed_differences"]
            for seed in (365, 366, 367):
                actual = (float(metrics[f"{condition}_seed{seed}", split]["macro_f1"])
                          - float(metrics[f"B_seed{seed}", split]["macro_f1"]))
                if not np.isclose(actual, differences[str(seed)], atol=1e-12, rtol=0):
                    raise ValueError(f"Paired difference mismatch: {split} {condition} {seed}")
            if not np.isclose(np.mean(list(differences.values())), result["mean_difference"], atol=1e-12, rtol=0):
                raise ValueError(f"Mean paired difference mismatch: {split} {condition}")
            low, high = result["bootstrap_mean_95_percentile_ci"]
            label = "Source" if split == "holdout" else "PlantDoc"
            lines.append(f"{label} & {condition}--B & {differences['365']:+.3f} & {differences['366']:+.3f} & "
                         f"{differences['367']:+.3f} & {result['mean_difference']:+.3f} & "
                         f"{result['seed_sample_sd']:.3f} & [{low:+.3f}, {high:+.3f}] \\\\")
    (PAPER / "paired_rows.tex").write_text("\n".join(lines) + "\n\\bottomrule\n", encoding="utf-8")
    records = json.loads((RUNS / "verification.json").read_text(encoding="utf-8"))
    if len(records) != 9 or {(r["condition"], r["seed"]) for r in records} != {
            (c, s) for c in ("B", "C50", "C100") for s in (365, 366, 367)}:
        raise ValueError("Incomplete matched checkpoint inventory")
    for r in records:
        path = RUNS / f"{r['condition']}_seed{r['seed']}" / "best.pt"
        if digest(path) != r["checkpoint_sha256"]:
            raise ValueError(f"Checkpoint hash mismatch: {path}")
    print("Verified manifest, inventory, checkpoints and prediction hashes; generated table rows and plot.")


if __name__ == "__main__":
    main()
