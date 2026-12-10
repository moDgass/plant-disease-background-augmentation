"""Code identity for reproducible runs in a repository without commits."""

import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def code_identity() -> dict:
    scripts = sorted(path for path in (ROOT / "scripts").iterdir()
                     if path.suffix in (".py", ".ps1"))
    files = {f"scripts/{path.name}": hashlib.sha256(path.read_bytes()).hexdigest()
             for path in scripts}
    result = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "--verify", "HEAD"],
        capture_output=True, text=True, check=False,
    )
    return {"git_head": result.stdout.strip() if result.returncode == 0 else None,
            "script_sha256": files}
