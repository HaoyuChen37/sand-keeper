"""Check the distributed file list from any working directory. Standard library only."""
import hashlib
import re
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "SHA256SUMS"


def verify():
    names = set()
    for line in INDEX.read_text(encoding="ascii").splitlines():
        digest, sep, name = line.partition("  ")
        if not sep or not re.fullmatch("[a-f0-9]{64}", digest):
            raise ValueError("Malformed digest line")
        if not re.fullmatch(r"[a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)*", name) or name in names:
            raise ValueError("Malformed or duplicated file name")
        path = ROOT / name
        if path.resolve() != path or not path.is_file() or ROOT not in path.parents:
            raise ValueError("Unsafe or missing entry " + name)
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Content changed " + name)
        names.add(name)
    if len(names) != 17 or not {"SandKeeper.blend", "checks/grade.py", "README.md"} <= names:
        raise ValueError("Incomplete list")
    print(f"PASS SHA-256 files={len(names)}")


if __name__ == "__main__":
    try:
        verify()
    except (OSError, ValueError) as exc:
        print("ERROR", exc, file=sys.stderr)
        sys.exit(1)

