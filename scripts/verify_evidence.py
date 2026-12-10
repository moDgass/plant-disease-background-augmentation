"""Verify the published compact evidence against its SHA-256 inventory."""

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def verify_evidence(directory: Path) -> int:
    directory = directory.resolve()
    entries = (directory / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    if not entries:
        raise ValueError("Evidence checksum inventory is empty")
    seen = set()
    for entry in entries:
        digest, separator, name = entry.partition("  ")
        if not separator or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise ValueError(f"Invalid evidence checksum entry: {entry!r}")
        path = (directory / name).resolve()
        if not path.is_relative_to(directory) or path in seen:
            raise ValueError(f"Invalid or duplicate evidence path: {name}")
        seen.add(path)
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != digest:
            raise ValueError(f"Evidence checksum mismatch: {name}")
    return len(seen)


if __name__ == "__main__":
    print(f"Verified {verify_evidence(ROOT / 'evidence')} evidence files.")
