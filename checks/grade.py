"""Measure a posed copy without saving it. Python 3.10+ and Blender 4.5.18 LTS."""
import argparse
import hashlib
import json
import math
import os
import platform
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
MASTER = HERE.parent / "SandKeeper.blend"
DIGEST = "f4c9db94c24d91044f312afbcaf9efee6dffdd0b696f088901b8648de2464f31"
PREFIX = "SK_RESULT "


def require(condition, message):
    if not condition:
        raise ValueError(message)


def source_check():
    require(MASTER.is_file(), "Place the unmodified master next to the checks folder.")
    require(hashlib.sha256(MASTER.read_bytes()).hexdigest() == DIGEST,
            "Source hash differs. Restore the original master before making test copies.")


def invoke(mode, blend, *extra):
    require(mode in {"read", "audit", "make"}, "Unknown action.")
    require(sys.version_info >= (3, 10), "Use Python 3.10 or later.")
    exe = shutil.which(os.environ.get("BLENDER") or "blender")
    require(exe, "Set BLENDER to the path of the local Blender executable.")
    path = Path(blend).expanduser().resolve()
    require(path.is_file() and path.suffix.lower() == ".blend", "Supply an existing .blend file.")
    # Start from factory settings in a temporary directory. No embedded script is needed.
    with tempfile.TemporaryDirectory(prefix="sand_") as wd:
        env = {k: v for k, v in os.environ.items() if k.upper() in {
            "PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT", "LANG", "LC_ALL",
            "PROCESSOR_ARCHITECTURE", "PROGRAMFILES", "SYSTEMDRIVE"}}
        env.update(HOME=wd, USERPROFILE=wd, TEMP=wd, TMP=wd, TMPDIR=wd,
                   BLENDER_USER_CONFIG=wd, BLENDER_USER_SCRIPTS=wd,
                   PYTHONDONTWRITEBYTECODE="1", OMP_NUM_THREADS="2", OPENBLAS_NUM_THREADS="1")
        command = [str(Path(exe).resolve()), "--background", "--factory-startup",
                   "--offline-mode", "--disable-autoexec", "-t", "2", "--python-exit-code",
                   "19", str(path), "--python", str(HERE / "measure.py"), "--", mode, *extra]
        proc = subprocess.run(command, env=env, cwd=wd, capture_output=True, timeout=240)
    output = proc.stdout.decode("utf-8", errors="replace")
    reports = [s[len(PREFIX):] for s in output.splitlines() if s.startswith(PREFIX)]
    if proc.returncode or len(reports) != 1:
        err = proc.stderr.decode("utf-8", errors="replace")
        detail = (output + "\n" + err).strip().splitlines()[-10:]
        raise ValueError("Blender could not evaluate this file.\n" + "\n".join(detail))
    data = json.loads(reports[0])
    require(data["mode"] == mode and data["ok"] is True, data.get("error", "Invalid Blender output."))
    return data


def show(data):
    print("Blender {} | Python {} | {} {} | frame 1 | m".format(
        data["blender"], platform.python_version(), platform.system(), platform.machine()))
    if data["mode"] == "audit":
        for s in data["notes"]:
            print(s)
    for row in data["lines"]:
        print(row)
    print("FAIL " + ",".join(data["failed"]) if data["failed"] else "PASS " + data["mode"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="Saved answer, or original master for --audit")
    opt = parser.add_mutually_exclusive_group()
    opt.add_argument("--audit", action="store_true", help="Verify source and probe skin deformation")
    opt.add_argument("--target", type=float, nargs=3, metavar=("X", "Y", "Z"),
                     help="Alternative orb centre in world metres for an instructor variant")
    a = parser.parse_args()
    if a.audit:
        source_check()
        require(hashlib.sha256(a.file.read_bytes()).hexdigest() == DIGEST,
                "Run --audit on the untouched source.")
        data = invoke("audit", a.file)
    else:
        target = a.target or []
        require(all(math.isfinite(x) and abs(x) < 1000 for x in target),
                "Target coordinates must be finite metres within the working scene.")
        data = invoke("read", a.file, *map(str, target))
    show(data)
    return 1 if data["failed"] else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        print("ERROR", exc, file=sys.stderr)
        sys.exit(2)

