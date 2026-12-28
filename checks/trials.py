"""Verify one successful saved answer and two isolated faults in fresh Blender processes."""
from pathlib import Path
import subprocess
import sys
import tempfile

from grade import invoke, require, source_check
from pose import make


def trials():
    source_check()
    expected = {"valid": [], "eyes": ["gaze.L", "gaze.R"], "pendulum": ["glass_up"]}
    with tempfile.TemporaryDirectory(prefix="trials_") as td:
        for variant, wanted in expected.items():
            dest = Path(td) / (variant + ".blend")
            make(dest, variant)
            report = invoke("read", dest)
            require(report["failed"] == wanted, "Unexpected failure set for " + variant)
            states = {line.split()[0]: line.split()[1] for line in report["lines"]}
            print("CASE {} | {} | eyes_deg={},{} glass_deg={} orb_mm={}".format(
                variant, ",".join(wanted) or "PASS", states["gaze.L"], states["gaze.R"],
                states["glass_up"], states["orb"]), flush=True)
    source_check()
    print("PASS saved copies 3/3")


if __name__ == "__main__":
    try:
        trials()
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        print("ERROR", exc, file=sys.stderr)
        sys.exit(2)

