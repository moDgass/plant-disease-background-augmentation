"""Generate source-only segmentation audit artifacts; no mask is auto-approved."""

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path, PurePosixPath

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

if __package__:
    from .audit_images import PV, PV_REV, git_blob_id, git_tree
else:
    from audit_images import PV, PV_REV, git_blob_id, git_tree

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "manifests" / "manifest.csv"
CHECKSUM = ROOT / "data" / "manifests" / "manifest.sha256"
SEGMENTED = ROOT / "data" / "raw" / "plantvillage" / "raw" / "segmented"


def read_training_rows() -> list[dict[str, str]]:
    data = MANIFEST.read_bytes()
    expected = CHECKSUM.read_text(encoding="utf-8").split()[0]
    if hashlib.sha256(data).hexdigest() != expected:
        raise RuntimeError("Frozen manifest checksum mismatch")
    with MANIFEST.open(encoding="utf-8", newline="") as stream:
        rows = [r for r in csv.DictReader(stream) if r["split"] == "train"]
    if not rows or any(r["dataset"] != "plantvillage" for r in rows):
        raise RuntimeError("Unexpected training cohort")
    return rows


def segmented_path(row: dict[str, str]) -> Path:
    source = PurePosixPath(row["original_path"])
    return SEGMENTED / source.parent.name / (source.stem + "_final_masked.jpg")


def derive_mask(rgb: np.ndarray, segmented: np.ndarray) -> tuple[np.ndarray, str]:
    if rgb.shape != segmented.shape or rgb.ndim != 3 or rgb.shape[2] != 3:
        raise ValueError(f"Image shape mismatch: {rgb.shape}, {segmented.shape}")
    foreground = segmented.max(axis=2) > 15
    foreground = ndimage.binary_fill_holes(foreground)
    foreground = ndimage.binary_dilation(foreground, iterations=4)
    fraction = float(foreground.mean())
    if fraction < 0.05 or fraction > 0.95:
        return foreground, f"implausible_foreground_fraction:{fraction:.4f}"
    return foreground, "needs_visual_review"


def composite(rgb: np.ndarray, mask: np.ndarray, background: np.ndarray) -> np.ndarray:
    if rgb.shape != background.shape or mask.shape != rgb.shape[:2]:
        raise ValueError("RGB, mask and background dimensions do not match")
    output = np.where(mask[:, :, None], rgb, background)
    if not np.array_equal(output[mask], rgb[mask]):
        raise RuntimeError("Foreground pixel preservation failed")
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--per-class", type=int, default=4)
    args = parser.parse_args()
    if args.per_class <= 0:
        parser.error("--per-class must be positive")
    if args.out.exists() and any(args.out.iterdir()):
        raise FileExistsError(f"Refusing to overwrite audit directory: {args.out}")
    rows = read_training_rows()
    tree = git_tree(PV, PV_REV)
    args.out.mkdir(parents=True, exist_ok=True)
    results = []
    chosen: Counter[str] = Counter()
    for row in rows:
        path = ROOT / row["local_path"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            raise RuntimeError(f"Source image changed: {path}")
        seg_path = segmented_path(row)
        if not seg_path.is_file():
            results.append({"id": row["id"], "label": row["label"],
                            "status": "missing_segmented", "foreground_fraction": "",
                            "segmented_sha256": ""})
            continue
        seg_bytes = seg_path.read_bytes()
        git_path = seg_path.relative_to(PV).as_posix()
        if git_path not in tree or git_blob_id(seg_bytes) != tree[git_path]:
            raise RuntimeError(f"Segmented image differs from pinned Git blob: {seg_path}")
        with Image.open(path) as image:
            rgb = np.asarray(image.convert("RGB"))
        with Image.open(seg_path) as image:
            seg = np.asarray(image.convert("RGB"))
        try:
            mask, status = derive_mask(rgb, seg)
        except ValueError as error:
            results.append({"id": row["id"], "label": row["label"],
                            "status": str(error), "foreground_fraction": "",
                            "segmented_sha256": hashlib.sha256(seg_bytes).hexdigest()})
            continue
        results.append({"id": row["id"], "label": row["label"], "status": status,
                        "foreground_fraction": f"{mask.mean():.6f}",
                        "segmented_sha256": hashlib.sha256(seg_bytes).hexdigest()})
        if chosen[row["label"]] < args.per_class:
            background = np.full_like(rgb, (73, 125, 155))
            mixed = composite(rgb, mask, background)
            h, w = mask.shape
            grid = Image.new("RGB", (w * 4, h + 28), "white")
            for x, image in enumerate((rgb, seg, np.repeat(mask[:, :, None] * 255, 3, axis=2).astype("uint8"), mixed)):
                grid.paste(Image.fromarray(image), (x * w, 28))
            ImageDraw.Draw(grid).text((4, 4), f"{row['label']} {row['id']}  original | segmented | mask | composite", fill="black")
            grid.save(args.out / f"{row['label']}_{row['id']}.png")
            chosen[row["label"]] += 1
    with (args.out / "mask_inventory.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(results[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    summary = {"total": len(rows), "statuses": dict(Counter(r["status"] for r in results)),
               "grids_by_class": dict(chosen), "approved_usable_masks": 0,
               "note": "Geometric checks alone do not verify leaf or lesion preservation."}
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
