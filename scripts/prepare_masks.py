"""Screen and freeze conservative source masks and a predetermined visual sample."""

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from skimage.morphology import convex_hull_image

from audit_images import PV, PV_REV, git_blob_id, git_tree
from audit_masks import MANIFEST, ROOT, composite, read_training_rows, segmented_path

METHOD = "segmented-convex-hull-margin5-dark-ring1500-v3"
SAMPLE_SEED = "mask-qa-v3-365"
CLASSES = ("early_blight", "late_blight", "bacterial_spot", "septoria_leaf_spot")


def conservative_mask(rgb: np.ndarray, segmented: np.ndarray) -> tuple[np.ndarray, str, float]:
    if rgb.shape != segmented.shape or rgb.ndim != 3 or rgb.shape[2] != 3:
        raise ValueError(f"Image shape mismatch: {rgb.shape}, {segmented.shape}")
    foreground = segmented.max(axis=2) > 15
    if foreground.mean() < 0.02:
        return foreground, "too_little_segmented_foreground", 0.0
    difference = np.abs(rgb.astype(np.int16) - segmented.astype(np.int16)).mean(axis=2)
    alignment = float(np.median(difference[foreground]))
    if alignment > 35:
        return foreground, "alignment_mismatch", alignment
    mask = ndimage.binary_dilation(convex_hull_image(foreground), iterations=5)
    if mask.mean() < 0.05:
        return mask, "mask_too_small", alignment
    if mask.mean() > 0.95:
        return mask, "mask_too_large", alignment
    border = np.concatenate((rgb[:8].reshape(-1, 3), rgb[-8:].reshape(-1, 3),
                             rgb[:, :8].reshape(-1, 3), rgb[:, -8:].reshape(-1, 3)))
    background_level = float(np.median(border, axis=0).mean())
    ring = ndimage.binary_dilation(mask, iterations=25) & ~mask
    dark = ring & (rgb.mean(axis=2) < background_level * 0.55)
    components, count = ndimage.label(dark)
    if count and np.bincount(components.ravel())[1:].max() >= 1500:
        return mask, "dark_region_outside_mask", alignment
    return mask, "eligible", alignment


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists() and any(args.out.iterdir()):
        raise FileExistsError(f"Refusing to overwrite: {args.out}")
    rows = read_training_rows()
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate training IDs")
    tree = git_tree(PV, PV_REV)
    args.out.mkdir(parents=True, exist_ok=True)
    mask_dir = args.out / "masks"
    mask_dir.mkdir()
    entries = []
    for row in rows:
        image_bytes = (ROOT / row["local_path"]).read_bytes()
        if hashlib.sha256(image_bytes).hexdigest() != row["sha256"]:
            raise RuntimeError(f"Changed source image: {row['id']}")
        seg_path = segmented_path(row)
        if not seg_path.is_file():
            entries.append(dict(id=row["id"], label=row["label"], status="missing_segmented",
                                segmented_sha256="", mask_sha256="", mask_fraction="", alignment_median=""))
            continue
        data = seg_path.read_bytes()
        git_path = seg_path.relative_to(PV).as_posix()
        if git_path not in tree or git_blob_id(data) != tree[git_path]:
            raise RuntimeError(f"Segmented image differs from pinned Git blob: {seg_path}")
        with Image.open(ROOT / row["local_path"]) as image:
            rgb = np.asarray(image.convert("RGB"))
        with Image.open(seg_path) as image:
            seg = np.asarray(image.convert("RGB"))
        mask, status, alignment = conservative_mask(rgb, seg)
        mask_hash = ""
        if status == "eligible":
            mask_path = mask_dir / f"{row['id']}.png"
            Image.fromarray(mask.astype(np.uint8) * 255).save(mask_path)
            mask_hash = hashlib.sha256(mask_path.read_bytes()).hexdigest()
        entries.append(dict(id=row["id"], label=row["label"], status=status,
                            segmented_sha256=hashlib.sha256(data).hexdigest(), mask_sha256=mask_hash,
                            mask_fraction=f"{mask.mean():.6f}", alignment_median=f"{alignment:.4f}"))
    inventory = args.out / "inventory.csv"
    with inventory.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(entries[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(entries)
    by_id = {r["id"]: r for r in rows}
    by_class = defaultdict(list)
    for entry in entries:
        if entry["status"] == "eligible":
            by_class[entry["label"]].append(entry)
    chosen = {}
    for label in CLASSES:
        candidates = by_class[label]
        ranked = sorted(candidates, key=lambda x: hashlib.sha256(f"{SAMPLE_SEED}:{x['id']}".encode()).digest())
        extreme = sorted(candidates, key=lambda x: float(x["mask_fraction"]))
        for item in ranked[:20]:
            chosen[item["id"]] = "random"
        for item in extreme[:2] + extreme[-2:]:
            chosen.setdefault(item["id"], "area_extreme")
    known_id = "68e8df20bebec3dade74"
    if known_id in by_id:
        chosen[known_id] = "known_failure"
    sample_dir = args.out / "sample"
    sample_dir.mkdir()
    with (args.out / "sample.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["id", "label", "selection"], lineterminator="\n")
        writer.writeheader()
        for image_id, reason in chosen.items():
            row = by_id[image_id]
            with Image.open(ROOT / row["local_path"]) as image:
                rgb = np.asarray(image.convert("RGB"))
            with Image.open(segmented_path(row)) as image:
                seg = np.asarray(image.convert("RGB"))
            mask, status, _ = conservative_mask(rgb, seg)
            if status != "eligible":
                raise RuntimeError(f"Sample unexpectedly ineligible: {image_id}")
            mixed = composite(rgb, mask, np.full_like(rgb, (73, 125, 155)))
            panels = [rgb, seg, np.repeat(mask[:, :, None].astype(np.uint8) * 255, 3, axis=2), mixed]
            grid = Image.new("RGB", (1024, 280), "white")
            for i, panel in enumerate(panels):
                grid.paste(Image.fromarray(panel), (256 * i, 24))
            ImageDraw.Draw(grid).text((3, 3), f"{row['label']} {image_id} {reason}: original | segmented | mask | composite", fill="black")
            grid.save(sample_dir / f"{row['label']}_{image_id}.png")
            writer.writerow(dict(id=image_id, label=row["label"], selection=reason))
    summary = {"method": METHOD, "sample_seed": SAMPLE_SEED,
               "manifest_sha256": hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),
               "inventory_sha256": hashlib.sha256(inventory.read_bytes()).hexdigest(),
               "counts": {label: dict(Counter(e["status"] for e in entries if e["label"] == label)) for label in CLASSES},
               "sample_count": len(chosen)}
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
