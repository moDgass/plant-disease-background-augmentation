"""Rebuild locked evaluation tables, paired bootstrap and figures from predictions."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support, f1_score

from baseline import CLASSES, MANIFEST, ROOT, load_rows

RUNS = ROOT / "outputs" / "final_matched_20261126"
BASELINE = ROOT / "outputs" / "baseline_full_20261126"
EVALUATION = ROOT / "outputs" / "locked_evaluation_20261127"
SEEDS = (365, 366, 367)
CONDITIONS = ("B", "C50", "C100")
MODELS = ("A",) + tuple(f"{c}_seed{s}" for s in SEEDS for c in CONDITIONS)
EXPECTED = {"validation": (152, 284, 320, 268), "holdout": (148, 284, 320, 264),
            "external_test": (8, 10, 5, 9)}
BOOTSTRAPS = 10000
BOOTSTRAP_SEED = 3652026


def read_predictions(path: Path, split: str, cohort: list[dict[str, str]]) -> np.ndarray:
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["id", "split", "label", "prediction"] + [f"prob_{c}" for c in CLASSES]:
            raise ValueError(f"Incorrect class order or columns: {path}")
        rows = list(reader)
    if len(rows) != len(cohort) or len({r["id"] for r in rows}) != len(rows):
        raise ValueError(f"Missing or duplicate prediction IDs: {path}")
    by_id = {r["id"]: r for r in rows}
    if set(by_id) != {r["id"] for r in cohort}:
        raise ValueError(f"Prediction cohort mismatch: {path}")
    ordered = [by_id[r["id"]] for r in cohort]
    if any(p["split"] != split or p["label"] != r["label"] for p, r in zip(ordered, cohort, strict=True)):
        raise ValueError(f"Incorrect split or labels: {path}")
    probs = np.array([[float(r[f"prob_{c}"]) for c in CLASSES] for r in ordered])
    if (not np.isfinite(probs).all() or (probs < 0).any() or (probs > 1).any()
            or not np.allclose(probs.sum(axis=1), 1, atol=1e-6)):
        raise ValueError(f"Invalid probabilities: {path}")
    pred = probs.argmax(axis=1)
    if [CLASSES[i] for i in pred] != [r["prediction"] for r in ordered]:
        raise ValueError(f"Prediction disagrees with probabilities: {path}")
    return pred


def prediction_path(model: str, split: str, predictions: Path, baseline: Path = BASELINE,
                    runs: Path = RUNS) -> Path:
    if split != "validation":
        return predictions / f"{model}_{split}.csv"
    if model == "A":
        return baseline / "validation_reload_predictions.csv"
    return runs / model / "validation_predictions.csv"


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def cluster_weights(cohort: list[dict[str, str]], rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    groups: dict[str, list[int]] = {}
    for i, row in enumerate(cohort):
        if not row["group_id"]:
            raise ValueError("Missing group ID")
        groups.setdefault(row["group_id"], []).append(i)
    mapping = np.empty(len(cohort), dtype=int)
    labels = []
    for j, indices in enumerate(groups.values()):
        group_labels = {cohort[i]["label"] for i in indices}
        if len(group_labels) != 1:
            raise ValueError("A resampling group spans classes")
        labels.append(CLASSES.index(group_labels.pop()))
        mapping[indices] = j
    labels_array = np.array(labels)
    weights = np.zeros((BOOTSTRAPS, len(groups)), dtype=np.int32)
    for cls in range(len(CLASSES)):
        indices = np.flatnonzero(labels_array == cls)
        if not len(indices):
            raise ValueError("Cannot stratify a missing class")
        weights[:, indices] = rng.multinomial(len(indices), np.full(len(indices), 1 / len(indices)),
                                               size=BOOTSTRAPS)
    return weights, mapping


def bootstrap_scores(y: np.ndarray, pred: np.ndarray, weights: np.ndarray, group: np.ndarray) -> np.ndarray:
    group_confusions = np.zeros((weights.shape[1], len(CLASSES) ** 2), dtype=np.int32)
    np.add.at(group_confusions, (group, y * len(CLASSES) + pred), 1)
    cm = (weights @ group_confusions).reshape(-1, len(CLASSES), len(CLASSES))
    tp = np.diagonal(cm, axis1=1, axis2=2)
    denominator = cm.sum(axis=1) + cm.sum(axis=2)
    per_class = np.divide(2 * tp, denominator, out=np.zeros_like(tp, dtype=float), where=denominator != 0)
    return per_class.mean(axis=1)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-root", type=Path, default=ROOT,
                        help="Root containing the original outputs layout (for example, evidence)")
    parser.add_argument("--predictions", type=Path)
    parser.add_argument("--out", type=Path, default=EVALUATION / "analysis")
    parser.add_argument("--skip-error-images", action="store_true",
                        help="Reproduce metrics without raw images or the matched-error image panel")
    args = parser.parse_args()
    evidence_root = args.evidence_root.resolve()
    runs = evidence_root / "outputs" / "final_matched_20261126"
    baseline = evidence_root / "outputs" / "baseline_full_20261126"
    args.predictions = (args.predictions or evidence_root / "outputs" /
                        "locked_evaluation_20261127" / "predictions").resolve()
    args.out = args.out.resolve()
    if hashlib.sha256(MANIFEST.read_bytes()).hexdigest() != \
            "231da03cd1a7bc8d93f6b0c179b1519c68b3401b4cbecb2396fa16b016f72db9":
        raise ValueError("Frozen manifest hash mismatch")
    if args.out.exists():
        raise FileExistsError(f"Use a fresh output directory: {args.out}")
    args.out.mkdir(parents=True)
    cohorts = {split: load_rows(split) for split in EXPECTED}
    predictions: dict[tuple[str, str], np.ndarray] = {}
    metrics, per_class, matrices = [], [], {}
    verification = json.loads((runs / "verification.json").read_text(encoding="utf-8"))
    val_scores = {f"{r['condition']}_seed{r['seed']}": r["validation_macro_f1"] for r in verification}
    baseline_meta = json.loads((baseline / "config_and_validation.json").read_text(encoding="utf-8"))
    val_scores["A"] = next(t["validation_macro_f1"] for t in baseline_meta["trials"]
                           if t["C"] == baseline_meta["selected_C"])
    hashes = {}
    for split, cohort in cohorts.items():
        if (len({r["id"] for r in cohort}) != len(cohort)
                or tuple(sum(r["label"] == c for r in cohort) for c in CLASSES) != EXPECTED[split]):
            raise ValueError(f"Invalid {split} cohort")
        y = np.array([CLASSES.index(r["label"]) for r in cohort])
        for model in MODELS:
            path = prediction_path(model, split, args.predictions, baseline, runs)
            hashes[str(path.relative_to(evidence_root))] = hashlib.sha256(path.read_bytes()).hexdigest()
            pred = read_predictions(path, split, cohort)
            predictions[model, split] = pred
            f1 = float(f1_score(y, pred, labels=list(range(4)), average="macro", zero_division=0))
            if split == "validation" and abs(f1 - val_scores[model]) > 1e-12:
                raise ValueError(f"Validation F1 does not match locked record: {model}")
            metrics.append({"model": model, "split": split, "accuracy": float(accuracy_score(y, pred)),
                            "macro_f1": f1, "n": len(y)})
            p, r, f, support = precision_recall_fscore_support(y, pred, labels=list(range(4)), zero_division=0)
            per_class.extend({"model": model, "split": split, "class": label, "precision": float(p[i]),
                              "recall": float(r[i]), "f1": float(f[i]), "support": int(support[i])}
                             for i, label in enumerate(CLASSES))
            matrices[f"{model}/{split}"] = confusion_matrix(y, pred, labels=list(range(4))).tolist()
    write_csv(args.out / "model_comparison.csv", ["model", "split", "accuracy", "macro_f1", "n"], metrics)
    write_csv(args.out / "per_class.csv", ["model", "split", "class", "precision", "recall", "f1", "support"],
              per_class)
    (args.out / "confusion_matrices.json").write_text(json.dumps({"class_order": CLASSES, "matrices": matrices},
                                                                indent=2) + "\n", encoding="utf-8")
    metric_index = {(r["model"], r["split"]): r for r in metrics}
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    comparisons = []
    for split in ("holdout", "external_test"):
        cohort = cohorts[split]
        y = np.array([CLASSES.index(r["label"]) for r in cohort])
        weights, groups = cluster_weights(cohort, rng)
        scores = {model: bootstrap_scores(y, predictions[model, split], weights, groups)
                  for model in MODELS if model != "A"}
        for treatment in ("C50", "C100"):
            deltas = [metric_index[f"{treatment}_seed{s}", split]["macro_f1"]
                      - metric_index[f"B_seed{s}", split]["macro_f1"] for s in SEEDS]
            boot = np.stack([scores[f"{treatment}_seed{s}"] - scores[f"B_seed{s}"] for s in SEEDS])
            comparisons.append({"split": split, "comparison": f"{treatment} - B",
                                "seed_differences": dict(zip(map(str, SEEDS), deltas, strict=True)),
                                "mean_difference": float(np.mean(deltas)),
                                "seed_sample_sd": float(np.std(deltas, ddof=1)),
                                "bootstrap_mean_95_percentile_ci": np.quantile(boot.mean(axis=0), [0.025, 0.975]).tolist(),
                                "bootstrap_seed_95_percentile_ci": {
                                    str(seed): np.quantile(boot[i], [0.025, 0.975]).tolist()
                                    for i, seed in enumerate(SEEDS)},
                                "n_groups": int(weights.shape[1])})
    (args.out / "paired_comparisons.json").write_text(json.dumps({
        "metric": "macro-F1 with fixed four classes and zero_division=0", "resamples": BOOTSTRAPS,
        "random_seed": BOOTSTRAP_SEED,
        "method": "paired class-stratified group bootstrap, same draws across conditions and seeds",
        "interval_scope": "finite-test uncertainty conditional on these three fitted seeds; not seed uncertainty",
        "external_group_caveat": "unknown provenance singleton placeholders assumed independent; may understate uncertainty",
        "missing_class_policy": "stratification retains every observed class; original cohorts must include all four",
        "comparisons": comparisons}, indent=2) + "\n", encoding="utf-8")
    (args.out / "prediction_sha256.json").write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf-8")

    fig, ax = plt.subplots(figsize=(7, 4.5))
    for seed in SEEDS:
        ax.plot([0, 50, 100], [metric_index[f"{c}_seed{seed}", "external_test"]["macro_f1"]
                               for c in CONDITIONS], marker="o", alpha=0.65, label=f"Seed {seed}")
    means = [np.mean([metric_index[f"{c}_seed{s}", "external_test"]["macro_f1"] for s in SEEDS])
             for c in CONDITIONS]
    ax.plot([0, 50, 100], means, color="black", marker="D", linewidth=2, label="Mean across seeds")
    ax.set(xlabel="Replacement probability among eligible images (%)", ylabel="PlantDoc macro-F1",
           title="Locked external evaluation (n = 32)", xticks=[0, 50, 100], ylim=(0, 1))
    ax.grid(alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(args.out / "replacement_frequency.png", dpi=180)
    plt.close(fig)

    cohort = cohorts["external_test"]
    y = np.array([CLASSES.index(r["label"]) for r in cohort])
    cases = []
    for treatment in ("C50", "C100"):
        for i, row in enumerate(cohort):
            changes = [int(predictions[f"{treatment}_seed{s}", "external_test"][i] == y[i])
                       - int(predictions[f"B_seed{s}", "external_test"][i] == y[i]) for s in SEEDS]
            cases.append({"treatment": treatment, "id": row["id"], "label": row["label"],
                          "wins": changes.count(1), "losses": changes.count(-1),
                          **{f"B_{s}": CLASSES[predictions[f"B_seed{s}", "external_test"][i]] for s in SEEDS},
                          **{f"{treatment}_{s}": CLASSES[predictions[f"{treatment}_seed{s}", "external_test"][i]]
                             for s in SEEDS}})
    case_fields = ["treatment", "id", "label", "wins", "losses"] + [f"B_{s}" for s in SEEDS] + \
                  [f"treatment_{s}" for s in SEEDS]
    for case in cases:
        treatment = case["treatment"]
        for seed in SEEDS:
            case[f"treatment_{seed}"] = case.pop(f"{treatment}_{seed}")
    write_csv(args.out / "matched_errors.csv", case_fields, cases)
    by_id = {row["id"]: row for row in cohort}
    fig, axes = plt.subplots(4, 4, figsize=(13, 11))
    selected = []
    for row_index, (treatment, outcome) in enumerate(
            (("C50", "wins"), ("C50", "losses"), ("C100", "wins"), ("C100", "losses"))):
        candidates = [c for c in cases if c["treatment"] == treatment and c[outcome] > 0]
        candidates.sort(key=lambda c: (-c[outcome], hashlib.sha256(
            f"matched-errors-365:{treatment}:{outcome}:{c['id']}".encode()).hexdigest()))
        for col, ax in enumerate(axes[row_index]):
            ax.axis("off")
            if col >= min(4, len(candidates)):
                continue
            case = candidates[col]
            source = by_id[case["id"]]
            if not args.skip_error_images:
                path = ROOT / source["local_path"]
                if hashlib.sha256(path.read_bytes()).hexdigest() != source["sha256"]:
                    raise ValueError(f"Image hash mismatch: {path}")
                with Image.open(path) as image:
                    ax.imshow(image.convert("RGB"))
            ax.set_title(f"{treatment} {outcome}: {case['id'][:8]}\n{case['label']}  +{case['wins']}/-{case['losses']}",
                         fontsize=8)
            selected.append({"treatment": treatment, "outcome": outcome, "id": case["id"]})
    fig.suptitle("Matched error examples: wins/losses across three seeds")
    fig.tight_layout()
    if not args.skip_error_images:
        fig.savefig(args.out / "matched_error_examples.png", dpi=150)
    plt.close(fig)
    (args.out / "selected_error_examples.json").write_text(json.dumps(selected, indent=2) + "\n", encoding="utf-8")
    report = [
        "# Locked evaluation",
        "",
        "Four-class order: " + ", ".join(CLASSES) + ". Rows in confusion matrices are true labels; columns are predictions.",
        "Source validation selected checkpoints; holdout and PlantDoc are separate evaluations.",
        "",
        "## Model comparison",
        "",
        "| Model | Split | n | Accuracy | Macro-F1 |",
        "|---|---|---:|---:|---:|",
    ]
    report.extend(f"| {r['model']} | {r['split']} | {r['n']} | {r['accuracy']:.4f} | {r['macro_f1']:.4f} |"
                  for r in metrics)
    report.extend(["", "## Paired macro-F1 differences", "",
                   "The 95% percentile intervals use 10,000 paired, class-stratified group bootstrap draws "
                   "(seed 3652026), with identical draws for all models and seeds. "
                   "They reflect test-set resampling conditional on the three fitted models; seed sample SD is separate. "
                   "Holdout uses known leaf groups; PlantDoc uses unknown-provenance singleton placeholders, "
                   "so dependence can make its interval too narrow. Stratification fixes the original class "
                   "composition in group counts and prevents missing classes; F1 uses four labels with zero division set to 0.",
                   "", "| Split | Comparison | Seed 365 | Seed 366 | Seed 367 | Mean | Seed SD | 95% CI for mean |",
                   "|---|---|---:|---:|---:|---:|---:|---|"])
    for item in comparisons:
        ci = item["bootstrap_mean_95_percentile_ci"]
        differences = item["seed_differences"]
        report.append(f"| {item['split']} | {item['comparison']} | {differences['365']:+.4f} | "
                      f"{differences['366']:+.4f} | {differences['367']:+.4f} | "
                      f"{item['mean_difference']:+.4f} | {item['seed_sample_sd']:.4f} | "
                      f"[{ci[0]:+.4f}, {ci[1]:+.4f}] |")
    report.extend(["", "## Observed treatment rates", "",
                   "Probabilities of 0%, 50%, and 100% apply per eligible training image per epoch. "
                   "Rates below are computed from the four saved epoch histories and include the shared ineligible cohort.",
                   "", "| Model | Replacements | Eligible rate | Full cohort rate |",
                   "|---|---:|---:|---:|"])
    for item in verification:
        model = f"{item['condition']}_seed{item['seed']}"
        history = json.loads((runs / model / "history.json").read_text(encoding="utf-8"))
        count = sum(epoch["replacements"] for epoch in history)
        if count != item["replacements"] or len(history) != 4:
            raise ValueError(f"History and verification mismatch: {model}")
        report.append(f"| {model} | {count} | {item['replacement_rate_eligible']:.2%} | "
                      f"{item['replacement_rate_all_images']:.2%} |")
    report.extend(["", "![Replacement frequency](replacement_frequency.png)", "",
                   "## Per-class metrics and confusion matrices", ""])
    for split in EXPECTED:
        report.extend([f"### {split}", "",
                       "| Model | Class | Precision | Recall | F1 | Support |",
                       "|---|---|---:|---:|---:|---:|"])
        report.extend(f"| {r['model']} | {r['class']} | {r['precision']:.4f} | {r['recall']:.4f} | "
                      f"{r['f1']:.4f} | {r['support']} |" for r in per_class if r["split"] == split)
        report.extend(["", "Confusion matrices (rows true, columns predicted, in the class order above):", ""])
        for model in MODELS:
            report.append(f"- **{model}:** `" + "; ".join(
                " ".join(str(value) for value in row) for row in matrices[f"{model}/{split}"]) + "`")
        report.append("")
    report.extend([
        "## Matched error inspection", "",
        "Examples were ranked separately for each treatment and outcome by the number of paired seeds "
        "where that treatment changed correctness relative to B, descending, with SHA-256 of "
        "`matched-errors-365:<treatment>:<wins-or-losses>:<id>` breaking ties. Up to four per group "
        "are displayed; the same image can have wins and losses across seeds or appear in both treatments. "
        "The complete image-level paired predictions are in `matched_errors.csv`. "
        "These descriptive examples cannot establish why a prediction changed.",
        "", ("Image panel omitted because --skip-error-images was specified."
             if args.skip_error_images else "![Matched error examples](matched_error_examples.png)"), "",
        "The 32-image external cohort is small, class labels and photo independence are uncertain, "
        "and the conservative masks can retain background or miss some leaf pixels. "
        "The locked four-epoch budget is compute-limited. No causal mechanism or external benefit is established.",
        "",
    ])
    (args.out / "report.md").write_text("\n".join(report), encoding="utf-8")
    print(f"Wrote analysis to {args.out}")


if __name__ == "__main__":
    main()
