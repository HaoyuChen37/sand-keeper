"""Create a posed copy next to the working directory, leaving the master untouched."""
import argparse
from pathlib import Path
import subprocess
import sys

from grade import MASTER, invoke, require, source_check


def make(out, variant):
    source_check()
    path = Path(out).expanduser().absolute()
    require(path.suffix.lower() == ".blend" and path.parent.is_dir(), "Choose a .blend in an existing folder.")
    require(not path.exists() and not path.is_symlink(), "Refusing to overwrite an existing entry.")
    require(path.resolve() != MASTER.resolve(), "Keep the master unchanged.")
    require(variant in {"valid", "eyes", "pendulum"}, "Unknown variant.")
    return invoke("make", MASTER, str(path.resolve()), variant)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", help="Unused .blend filename")
    parser.add_argument("--fault", choices=("eyes", "pendulum"),
                        help="Intentionally freeze the eyes or mute world-up")
    args = parser.parse_args()
    try:
        data = make(args.output, args.fault or "valid")
        print("COPY", data["variant"])
        print("WRIST_WORLD", data["wrist"])
        print("SIGHT_WORLD", data["sight"])
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        print("ERROR", exc, file=sys.stderr)
        sys.exit(2)

