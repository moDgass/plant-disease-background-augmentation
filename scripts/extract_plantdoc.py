"""Extract selected PlantDoc Git paths on Windows without losing filenames."""

import json
import subprocess
from pathlib import Path, PurePosixPath
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT / "data" / "raw" / "plantdoc"
DEST = ROOT / "data" / "raw" / "plantdoc_files"
REVISION = "5467f6012d78d1c446145d5f582da6096f852ae8"
CLASSES = (
    "Tomato Early blight leaf",
    "Tomato leaf late blight",
    "Tomato leaf bacterial spot",
    "Tomato Septoria leaf spot",
)


def main() -> None:
    actual = subprocess.check_output(
        ["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True
    ).strip()
    if actual != REVISION:
        raise RuntimeError(f"Unexpected PlantDoc revision: {actual}")
    paths = ["README.md", "LICENSE.txt"]
    paths.extend(f"{split}/{label}" for split in ("train", "test") for label in CLASSES)
    tree = subprocess.check_output(
        ["git", "-C", str(REPO), "ls-tree", "-r", "-z", REVISION, "--", *paths]
    )
    entries = []
    for record in tree.split(b"\0"):
        if not record:
            continue
        header, name = record.split(b"\t", 1)
        mode, kind, oid = header.split(b" ")
        if mode != b"100644" or kind != b"blob":
            raise RuntimeError(f"Unexpected Git tree entry: {record!r}")
        entries.append((oid.decode("ascii"), name.decode("utf-8")))
    if not entries:
        raise RuntimeError("No selected files found in pinned tree")

    process = subprocess.Popen(
        ["git", "-C", str(REPO), "cat-file", "--batch"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    )
    if process.stdin is None or process.stdout is None:
        raise RuntimeError("Could not open git cat-file streams")
    mapping = []
    try:
        for oid, name in entries:
            original = PurePosixPath(name)
            if original.is_absolute() or ".." in original.parts:
                raise RuntimeError(f"Unsafe Git path: {name}")
            # Encoding '%' too makes this transformation reversible.
            safe_name = quote(original.name, safe=" ._()-+")
            if safe_name.endswith((" ", ".")):
                raise RuntimeError(f"Unsupported trailing character: {name}")
            local = Path(*original.parts[:-1], safe_name)
            destination = DEST / local
            process.stdin.write((oid + "\n").encode("ascii"))
            process.stdin.flush()
            header = process.stdout.readline().split()
            if len(header) != 3 or header[:2] != [oid.encode(), b"blob"]:
                raise RuntimeError(f"Unexpected Git object response: {header!r}")
            data = process.stdout.read(int(header[2]))
            if len(data) != int(header[2]) or process.stdout.read(1) != b"\n":
                raise RuntimeError(f"Incomplete Git object: {oid}")
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists():
                if destination.read_bytes() != data:
                    raise RuntimeError(f"Existing file differs: {destination}")
            else:
                destination.write_bytes(data)
            mapping.append({"upstream_path": name, "local_path": local.as_posix()})
    finally:
        process.stdin.close()
        process.stdout.close()
        returncode = process.wait()
    if returncode:
        raise RuntimeError(f"git cat-file failed with exit code {returncode}")
    mapping.sort(key=lambda row: row["upstream_path"])
    encoded = json.dumps(mapping, indent=2, ensure_ascii=False) + "\n"
    map_path = DEST / "path_mapping.json"
    if map_path.exists() and map_path.read_text(encoding="utf-8") != encoded:
        raise RuntimeError("Existing path mapping differs; inspect before replacing")
    map_path.write_text(encoded, encoding="utf-8")
    print(f"Extracted or verified {len(mapping)} files from {REVISION}")


if __name__ == "__main__":
    main()
