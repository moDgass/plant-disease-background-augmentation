"""Train or export predictions from a shared MobileNetV3-Small pipeline."""

import argparse
import csv
import hashlib
import json
import os
import random
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from sklearn.metrics import f1_score
from torch import nn
from torchvision import transforms
from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small

from audit_masks import ROOT, composite
from baseline import CLASSES, MANIFEST, load_rows
from prepare_masks import METHOD
from provenance import code_identity

MEAN = (0.485, 0.456, 0.406)
STD = (0.229, 0.224, 0.225)


def keyed_seed(*values: object) -> int:
    payload = ":".join(map(str, values)).encode("utf-8")
    return int.from_bytes(hashlib.sha256(payload).digest()[:8], "big") % (2**63 - 1)


def transform(training: bool) -> transforms.Compose:
    ops = [transforms.Resize((224, 224))]
    if training:
        ops.extend([transforms.RandomHorizontalFlip(), transforms.ColorJitter(brightness=0.1, contrast=0.1, saturation=0.1)])
    ops.extend([transforms.ToTensor(), transforms.Normalize(MEAN, STD)])
    return transforms.Compose(ops)


def read_eligibility(directory: Path, train: list[dict[str, str]]) -> dict[str, str]:
    summary = json.loads((directory / "summary.json").read_text(encoding="utf-8"))
    inventory = directory / "inventory.csv"
    if summary["method"] != METHOD:
        raise ValueError("Mask method mismatch")
    if summary["manifest_sha256"] != hashlib.sha256(MANIFEST.read_bytes()).hexdigest():
        raise ValueError("Mask manifest mismatch")
    if summary["inventory_sha256"] != hashlib.sha256(inventory.read_bytes()).hexdigest():
        raise ValueError("Mask inventory hash mismatch")
    with inventory.open(encoding="utf-8", newline="") as stream:
        entries = list(csv.DictReader(stream))
    available = {r["id"]: r["label"] for r in train}
    if len(available) != len(train):
        raise ValueError("Duplicate training image ID")
    eligible = {}
    seen = set()
    for row in entries:
        if row["id"] not in available or row["id"] in seen:
            raise ValueError(f"Unknown or duplicate mask image ID: {row['id']}")
        if row["label"] != available[row["id"]]:
            raise ValueError(f"Mask label mismatch: {row['id']}")
        seen.add(row["id"])
        if row["status"] == "eligible":
            path = directory / "masks" / f"{row['id']}.png"
            if hashlib.sha256(path.read_bytes()).hexdigest() != row["mask_sha256"]:
                raise ValueError(f"Mask hash mismatch: {row['id']}")
            eligible[row["id"]] = row["mask_sha256"]
        elif row["status"] not in {"missing_segmented", "too_little_segmented_foreground",
                                   "alignment_mismatch", "mask_too_small", "mask_too_large",
                                   "dark_region_outside_mask"} or row["mask_sha256"]:
            raise ValueError(f"Invalid rejected mask entry: {row['id']}")
    if seen != set(available):
        raise ValueError(f"Mask inventory missing {len(set(available) - seen)} training IDs")
    return eligible


def image_tensor(row: dict[str, str], train: bool, seed: int, epoch: int,
                 probability: float, background_seed: int, approvals: dict[str, str],
                 mask_dir: Path | None = None) -> tuple[torch.Tensor, bool]:
    path = ROOT / row["local_path"]
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != row["sha256"]:
        raise RuntimeError(f"Source image changed: {path}")
    with Image.open(path) as image:
        rgb = np.asarray(image.convert("RGB"))
    replaced = False
    if train and probability and row["id"] in approvals:
        rng = np.random.default_rng(keyed_seed(background_seed, epoch, row["id"]))
        if rng.random() < probability:
            if mask_dir is None:
                raise RuntimeError("Mask directory required")
            mask_path = mask_dir / "masks" / f"{row['id']}.png"
            if hashlib.sha256(mask_path.read_bytes()).hexdigest() != approvals[row["id"]]:
                raise RuntimeError(f"Mask changed: {mask_path}")
            with Image.open(mask_path) as image:
                mask = np.asarray(image.convert("L")) > 0
            color = rng.integers(32, 224, size=(1, 1, 3), dtype=np.uint8)
            background = np.broadcast_to(color, rgb.shape)
            rgb = composite(rgb, mask, background)
            replaced = True
    with torch.random.fork_rng():
        torch.manual_seed(keyed_seed(seed, epoch, row["id"], "ordinary"))
        result = transform(train)(Image.fromarray(rgb))
    return result, replaced


def make_model(pretrained: bool) -> nn.Module:
    model = mobilenet_v3_small(weights=MobileNet_V3_Small_Weights.IMAGENET1K_V1 if pretrained else None)
    model.classifier[3] = nn.Linear(model.classifier[3].in_features, len(CLASSES))
    return model


def save_checkpoint(checkpoint: dict, path: Path) -> None:
    temporary = path.with_suffix(".pt.tmp")
    torch.save(checkpoint, temporary)
    temporary.replace(path)


def evaluate(model: nn.Module, rows: list[dict[str, str]], batch_size: int, device: torch.device) -> tuple[np.ndarray, float]:
    model.eval()
    probs = []
    with torch.inference_mode():
        for start in range(0, len(rows), batch_size):
            batch = torch.stack([image_tensor(r, False, 0, 0, 0, 0, {})[0] for r in rows[start:start + batch_size]]).to(device)
            probs.append(model(batch).softmax(dim=1).cpu().numpy())
    array = np.concatenate(probs)
    if not np.isfinite(array).all():
        raise RuntimeError("Non-finite model predictions")
    labels = [CLASSES.index(r["label"]) for r in rows]
    score = float(f1_score(labels, array.argmax(axis=1), labels=list(range(4)), average="macro", zero_division=0))
    return array, score


def train(args: argparse.Namespace) -> None:
    rows = load_rows("train", args.limit_per_class)
    validation = load_rows("validation", args.limit_per_class)
    probability = {"B": 0.0, "C50": 0.5, "C100": 1.0}[args.condition]
    all_train = load_rows("train")
    approvals = read_eligibility(args.mask_inventory, all_train) if args.mask_inventory else {}
    approvals = {r["id"]: approvals[r["id"]] for r in rows if r["id"] in approvals}
    if probability and not approvals:
        raise RuntimeError("Replacement condition requires a valid eligible mask inventory")
    if len(rows) % args.batch_size == 1:
        raise ValueError("Final training batch would contain one image; choose a different batch size")
    review_hash = hashlib.sha256((args.mask_inventory / "inventory.csv").read_bytes()).hexdigest() if args.mask_inventory else None
    config = {"condition": args.condition, "probability": probability, "seed": args.seed,
              "background_seed": args.background_seed, "epochs": args.epochs, "batch_size": args.batch_size,
              "learning_rate": args.learning_rate, "limit_per_class": args.limit_per_class,
              "manifest_sha256": hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),
              "mask_inventory_sha256": review_hash, "mask_method": METHOD if args.mask_inventory else None,
              "classes": CLASSES,
              "eligible_training_masks": len(approvals), "training_images": len(rows),
              "eligible_by_class": {label: sum(r["label"] == label and r["id"] in approvals for r in rows)
                                    for label in CLASSES},
              "code_identity": code_identity(),
              "weights": "MobileNet_V3_Small_Weights.IMAGENET1K_V1", "image_size": 224,
              "cpu_threads": torch.get_num_threads(),
              "thread_environment": {key: os.environ.get(key) for key in
                                     ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS")},
              "normalization_mean": MEAN, "normalization_std": STD,
              "optimizer": "AdamW", "scheduler": "CosineAnnealingLR",
              "selection": "source validation macro-F1; first epoch wins ties"}
    # Normalize tuples to JSON lists so the saved configuration round-trips exactly.
    config = json.loads(json.dumps(config))
    args.out.mkdir(parents=True, exist_ok=True)
    last_path = args.out / "last.pt"
    if not args.resume and any(args.out.iterdir()):
        raise FileExistsError(f"Nonempty run directory: {args.out}")
    if args.resume and not last_path.is_file():
        raise FileNotFoundError(f"No checkpoint to resume: {last_path}")
    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = make_model(not args.resume).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)
    start = 0
    best = -1.0
    history = []
    if args.resume:
        checkpoint = torch.load(last_path, map_location=device, weights_only=False)
        if checkpoint["config"] != config:
            raise ValueError("Resume configuration differs from saved run")
        model.load_state_dict(checkpoint["model"])
        optimizer.load_state_dict(checkpoint["optimizer"])
        scheduler.load_state_dict(checkpoint["scheduler"])
        start = checkpoint["epoch"] + 1
        best = checkpoint["best"]
        history = checkpoint["history"]
        torch.set_rng_state(checkpoint["torch_rng"].cpu())
        if device.type == "cuda":
            torch.cuda.set_rng_state_all(checkpoint["cuda_rng"])
    (args.out / "resolved_config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    criterion = nn.CrossEntropyLoss()
    for epoch in range(start, args.epochs):
        started = time.perf_counter()
        model.train()
        order = np.random.default_rng(keyed_seed(args.seed, epoch, "order")).permutation(len(rows))
        total_loss = 0.0
        replacements = 0
        replaced_by_class = dict.fromkeys(CLASSES, 0)
        for offset in range(0, len(order), args.batch_size):
            batch_rows = [rows[int(i)] for i in order[offset:offset + args.batch_size]]
            if len(batch_rows) == 1:
                raise ValueError("Final training batch has one image; choose a different batch size")
            images = [image_tensor(r, True, args.seed, epoch, probability, args.background_seed, approvals,
                                   args.mask_inventory) for r in batch_rows]
            for row, (_, replaced) in zip(batch_rows, images, strict=True):
                if replaced:
                    replacements += 1
                    replaced_by_class[row["label"]] += 1
            x = torch.stack([image for image, _ in images]).to(device)
            y = torch.tensor([CLASSES.index(r["label"]) for r in batch_rows], device=device)
            optimizer.zero_grad(set_to_none=True)
            loss = criterion(model(x), y)
            if not torch.isfinite(loss):
                raise RuntimeError("Non-finite training loss")
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * len(batch_rows)
        scheduler.step()
        _, score = evaluate(model, validation, args.batch_size, device)
        improved = score > best
        best = max(best, score)
        history.append({"epoch": epoch + 1, "training_loss": total_loss / len(rows),
                        "validation_macro_f1": score, "replacements": replacements,
                        "replacement_rate_all_images": replacements / len(rows),
                        "replacement_rate_eligible": replacements / len(approvals) if approvals else None,
                        "replacements_by_class": replaced_by_class,
                        "epoch_seconds": time.perf_counter() - started})
        checkpoint = {"model": model.state_dict(), "optimizer": optimizer.state_dict(), "scheduler": scheduler.state_dict(),
                      "config": config, "epoch": epoch, "best": best, "history": history,
                      "torch_rng": torch.get_rng_state(), "cuda_rng": torch.cuda.get_rng_state_all() if device.type == "cuda" else []}
        if improved:
            save_checkpoint(checkpoint, args.out / "best.pt")
        save_checkpoint(checkpoint, last_path)
        (args.out / "history.json").write_text(json.dumps(history, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(history[-1]), flush=True)
        if args.stop_after_epoch is not None and epoch + 1 >= args.stop_after_epoch:
            break


def predict(args: argparse.Namespace) -> None:
    if args.output.exists():
        raise FileExistsError(f"Prediction output exists: {args.output}")
    checkpoint = torch.load(args.checkpoint, map_location="cpu", weights_only=False)
    if checkpoint["config"]["manifest_sha256"] != hashlib.sha256(MANIFEST.read_bytes()).hexdigest():
        raise RuntimeError("Checkpoint manifest does not match")
    if tuple(checkpoint["config"]["classes"]) != CLASSES:
        raise RuntimeError("Checkpoint class order does not match")
    model = make_model(False)
    model.load_state_dict(checkpoint["model"])
    rows = load_rows(args.split, args.limit_per_class)
    probs, _ = evaluate(model, rows, args.batch_size, torch.device("cpu"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["id", "split", "label", "prediction"] + [f"prob_{c}" for c in CLASSES])
        for row, values in zip(rows, probs, strict=True):
            writer.writerow([row["id"], args.split, row["label"], CLASSES[int(values.argmax())], *values.tolist()])
    print(f"Exported {len(rows)} predictions")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    fit = commands.add_parser("train")
    fit.add_argument("--out", type=Path, required=True)
    fit.add_argument("--condition", choices=("B", "C50", "C100"), required=True)
    fit.add_argument("--mask-inventory", type=Path)
    fit.add_argument("--seed", type=int, default=365)
    fit.add_argument("--background-seed", type=int, default=1365)
    fit.add_argument("--epochs", type=int, default=1)
    fit.add_argument("--batch-size", type=int, default=8)
    fit.add_argument("--learning-rate", type=float, default=0.0001)
    fit.add_argument("--limit-per-class", type=int)
    fit.add_argument("--resume", action="store_true")
    fit.add_argument("--stop-after-epoch", type=int, help="Stop at an epoch boundary; preserve the planned schedule")
    pred = commands.add_parser("predict")
    pred.add_argument("--checkpoint", type=Path, required=True)
    pred.add_argument("--split", choices=("validation", "holdout", "external_test"), required=True)
    pred.add_argument("--output", type=Path, required=True)
    pred.add_argument("--batch-size", type=int, default=8)
    pred.add_argument("--limit-per-class", type=int)
    args = parser.parse_args()
    if args.batch_size < 2:
        parser.error("--batch-size must be at least 2")
    if args.command == "train":
        if args.epochs < 1 or args.learning_rate <= 0:
            parser.error("epochs and learning rate must be positive")
        if args.stop_after_epoch is not None and not 1 <= args.stop_after_epoch <= args.epochs:
            parser.error("--stop-after-epoch must be between 1 and --epochs")
        train(args)
    else:
        predict(args)


if __name__ == "__main__":
    main()
