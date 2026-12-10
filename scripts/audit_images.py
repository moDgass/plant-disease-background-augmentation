"""Inventory selected files and screen duplicate candidates without model use."""

import csv
import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError
from scipy.fft import dctn

ROOT = Path(__file__).resolve().parents[1]
PV = ROOT / "data" / "raw" / "plantvillage"
PD = ROOT / "data" / "raw" / "plantdoc_files"
OUT = ROOT / "data" / "audit"
PV_REV = "7f7ecc7e1eaca78107e3affe7cb5abd9427e139a"
PD_REV = "5467f6012d78d1c446145d5f582da6096f852ae8"
CLASSES = {
    "early_blight": ("Tomato___Early_blight", "Tomato Early blight leaf"),
    "late_blight": ("Tomato___Late_blight", "Tomato leaf late blight"),
    "bacterial_spot": ("Tomato___Bacterial_spot", "Tomato leaf bacterial spot"),
    "septoria_leaf_spot": ("Tomato___Septoria_leaf_spot", "Tomato Septoria leaf spot"),
}
EXPECTED = {
    "early_blight": (1000, 9),
    "late_blight": (1909, 10),
    "bacterial_spot": (2127, 9),
    "septoria_leaf_spot": (1771, 11),
}


def git_tree(repo: Path, revision: str) -> dict[str, str]:
    actual = subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True
    ).strip()
    if actual != revision:
        raise RuntimeError(f"Unexpected revision in {repo}: {actual}")
    output = subprocess.check_output(
        ["git", "-C", str(repo), "ls-tree", "-r", "-z", revision]
    )
    result = {}
    for record in output.split(b"\0"):
        if record:
            header, name = record.split(b"\t", 1)
            mode, kind, oid = header.split(b" ")
            if kind == b"blob" and mode == b"100644":
                result[name.decode("utf-8")] = oid.decode("ascii")
    return result


def git_blob_id(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()


def bits_to_int(bits: np.ndarray) -> int:
    value = 0
    for bit in bits.flat:
        value = (value << 1) | int(bit)
    return value


def fingerprint(image: Image.Image) -> tuple[int, int]:
    gray = ImageOps.exif_transpose(image).convert("L")
    d = np.asarray(gray.resize((9, 8), Image.Resampling.LANCZOS))
    dhash = bits_to_int(d[:, 1:] > d[:, :-1])
    a = np.asarray(gray.resize((32, 32), Image.Resampling.LANCZOS), dtype=float)
    coeff = dctn(a, type=2, norm="ortho")[:8, :8].flatten()[1:]
    phash = bits_to_int(coeff > np.median(coeff))
    return dhash, phash


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    if path.exists() and path.read_bytes() != temporary.read_bytes():
        temporary.unlink()
        raise RuntimeError(f"Refusing to overwrite changed audit file: {path}")
    temporary.replace(path)


def main() -> None:
    pv_tree = git_tree(PV, PV_REV)
    pd_tree = git_tree(ROOT / "data" / "raw" / "plantdoc", PD_REV)
    leaf_bytes = (PV / "leaf-map.json").read_bytes()
    if git_blob_id(leaf_bytes) != pv_tree["leaf-map.json"]:
        raise RuntimeError("PlantVillage leaf map does not match pinned revision")
    leaf_map = json.loads((PV / "leaf-map.json").read_text(encoding="utf-8"))
    mapping = json.loads((PD / "path_mapping.json").read_text(encoding="utf-8"))
    reverse = {row["local_path"]: row["upstream_path"] for row in mapping}
    if len(reverse) != len(mapping):
        raise RuntimeError("PlantDoc local path collision")
    candidates = []
    for label, (pv_folder, pd_folder) in CLASSES.items():
        pv_files = sorted((PV / "raw" / "color" / pv_folder).glob("*"))
        test = sorted((PD / "test" / pd_folder).glob("*"))
        if (len(pv_files), len(test)) != EXPECTED[label]:
            raise RuntimeError(f"Unexpected candidate counts for {label}: {len(pv_files)}, {len(test)}")
        candidates.extend(("plantvillage", label, p) for p in pv_files)
        candidates.extend(("plantdoc_test", label, p) for p in test)
        train = sorted((PD / "train" / pd_folder).glob("*"))
        candidates.extend(("plantdoc_train_audit_only", label, p) for p in train)
        expected_pv = {p for p in pv_tree if p.startswith(f"raw/color/{pv_folder}/")}
        actual_pv = {p.relative_to(PV).as_posix() for p in pv_files}
        if expected_pv != actual_pv:
            raise RuntimeError(f"PlantVillage tree and local files differ: {pv_folder}")
        for split, files in (("train", train), ("test", test)):
            expected_pd = {p for p in pd_tree if p.startswith(f"{split}/{pd_folder}/")}
            actual_pd = {reverse[p.relative_to(PD).as_posix()] for p in files}
            if expected_pd != actual_pd:
                raise RuntimeError(f"PlantDoc tree and local files differ: {split}/{pd_folder}")
    rows = []
    hashes = []
    for dataset, label, path in candidates:
        if not path.is_file():
            raise RuntimeError(f"Unexpected non-file: {path}")
        file_bytes = path.read_bytes()
        sha = hashlib.sha256(file_bytes).hexdigest()
        original = path.relative_to(PV if dataset == "plantvillage" else PD).as_posix()
        if dataset != "plantvillage":
            original = reverse[original]
        tree = pv_tree if dataset == "plantvillage" else pd_tree
        if original not in tree or git_blob_id(file_bytes) != tree[original]:
            raise RuntimeError(f"File does not match pinned Git blob: {dataset}:{original}")
        identity = hashlib.sha256(f"{dataset}:{original}".encode("utf-8")).hexdigest()[:20]
        source_group = ""
        group_status = "unknown"
        if dataset == "plantvillage":
            key = path.stem.split("___")[-1].split("copy")[0].strip().lower()
            options = sorted(set(
                item for item in leaf_map.get(key, [])
                if item.startswith(path.parent.name + ":::")
            ))
            if len(options) == 1:
                source_group = options[0]
                group_status = "upstream_leaf_map"
            elif len(options) > 1:
                group_status = "ambiguous_upstream_leaf_map"
        row = {
            "id": identity, "dataset": dataset,
            "version": PV_REV if dataset == "plantvillage" else PD_REV,
            "label": label, "original_path": original,
            "local_path": path.relative_to(ROOT).as_posix(), "sha256": sha,
            "width": "", "height": "", "mode": "", "decode_error": "",
            "source_group": source_group, "group_status": group_status,
        }
        try:
            with Image.open(path) as image:
                image.load()
                row["width"], row["height"] = image.size
                row["mode"] = image.mode
                dhash, phash = fingerprint(image)
                hashes.append((identity, dataset, sha, dhash, phash))
        except (UnidentifiedImageError, OSError, ValueError) as error:
            row["decode_error"] = f"{type(error).__name__}: {error}"
        rows.append(row)
    fields = list(rows[0])
    write_csv(OUT / "inventory.csv", fields, rows)

    pairs = []
    for i, (id_a, ds_a, sha_a, d_a, p_a) in enumerate(hashes):
        for id_b, ds_b, sha_b, d_b, p_b in hashes[i + 1:]:
            # Within PlantDoc train is irrelevant; retain all other pairs.
            if ds_a == ds_b == "plantdoc_train_audit_only":
                continue
            exact = sha_a == sha_b
            dd = (d_a ^ d_b).bit_count()
            if not exact and dd > 4:
                continue
            dp = (p_a ^ p_b).bit_count()
            if exact or dp <= 6:
                pairs.append({
                    "id_a": id_a, "id_b": id_b, "exact_sha256": str(exact).lower(),
                    "dhash_distance": dd, "phash_distance": dp,
                    "review_decision": "", "review_note": "",
                })
    write_csv(
        OUT / "duplicate_candidates.csv",
        ["id_a", "id_b", "exact_sha256", "dhash_distance", "phash_distance",
         "review_decision", "review_note"],
        pairs,
    )
    print(f"Inventoried {len(rows)} files; decode failures: {sum(bool(r['decode_error']) for r in rows)}")
    print(f"Duplicate candidates: {len(pairs)}; byte-identical: {sum(p['exact_sha256'] == 'true' for p in pairs)}")
    print("Counts:", dict(Counter((r["dataset"], r["label"]) for r in rows)))
    print("Leaf provenance:", dict(Counter((r["dataset"], r["group_status"]) for r in rows)))


if __name__ == "__main__":
    main()
